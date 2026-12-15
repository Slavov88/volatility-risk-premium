"""Replay the revised manuscript from derived ratios and the original dated forecasts."""
import argparse
import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RS = HERE.parents[1] / "research/short_history_pooling"
RES = RS / "results"
PANEL = HERE / "ratios.csv.gz"
STUDY = RES / "e123_20261214T151529Z"
HOLDOUT = RES / "holdout12_20261214T163213Z"
INTL = RES / "intl15_20261214T164957Z"
sys.path.insert(0, str(RS))
from pilot import MIN_OBS, MATURITY, block_indices, nonoverlapping, pinball, sha256
from pilot2 import TARGETS
from es13 import fz0
from intl15 import EQUITY, CRYPTO

US = ["SPX", *TARGETS]
LEVELS = (.90, .95)
DRAWS = 1999


def save_json(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")


def export_panel(retrieved):
    """Optional rebuild from the two market panels and the Test 11 feature history."""
    build = RS / "data_build"
    us = pd.read_csv(build / "etf_panel.csv.gz")
    us = us[us.market.isin(US)]
    intl = pd.read_csv(build / "intl_panel.csv")
    features = pd.read_csv(build / "features.csv.gz").sort_values(["market", "origin"])
    # The state signal needs the current and 251 earlier feature observations.
    features["eligible"] = features.groupby("market").logQ.transform(
        lambda s: s.rolling(252).count() == 252
    )
    panel = pd.concat([us, intl], ignore_index=True)
    panel = panel.merge(features[["market", "origin", "eligible"]], how="left",
                        on=["market", "origin"], validate="one_to_one")
    panel["eligible"] = panel.eligible.eq(True).astype(int)
    content = panel.sort_values(["market", "origin"]).to_csv(index=False, lineterminator="\n")
    PANEL.write_bytes(gzip.compress(content.encode(), mtime=0))
    manifest = json.loads((build / "intl_manifest.json").read_text())
    save_json(HERE / "inputs.json", {
        "panel_sha256": sha256(PANEL),
        "us_sha256": json.loads((build / "panel_manifest.json").read_text())["source_sha256"],
        "international_sha256": {k: v["sha256"] for k, v in manifest["raw"].items()},
        "international_retrieved": retrieved,
        "original_international_panel_sha256": json.loads((INTL / "manifest.json").read_text())["panel_sha256"],
        "rebuilt_international_panel_sha256": sha256(build / "intl_panel.csv"),
    })


def calibrate(panel):
    train = panel[panel.market.isin(US) & (panel.origin <= "2016-11-30")]
    retained = train[train.eligible == 1].rv_iv.to_numpy()
    fixed = dict(zip(LEVELS, np.quantile(retained, LEVELS)))
    archived = json.loads((HOLDOUT / "results.json").read_text())["fixed"]
    for q in LEVELS:
        np.testing.assert_allclose(fixed[q], archived[str(q)], rtol=1e-12)
    return dict(n=len(train), retained=len(retained), fixed=fixed,
                full=dict(zip(LEVELS, np.quantile(train.rv_iv, LEVELS))),
                tail_mean=retained[retained > fixed[.95]].mean())


def counts(n, seed):
    draws = block_indices(n, DRAWS, np.random.default_rng(seed))
    return np.stack([np.bincount(draw, minlength=n) for draw in draws]).astype(float)


def interval(point, boot):
    return [float(point), *np.quantile(boot, [.025, .975]).tolist()]


def relative_gain(a, b, weights):
    """Average of paired loss reductions across ETF/quantile columns, clustered by date."""
    total_a, total_b = weights @ a, weights @ b
    valid = (total_b > 0).all(axis=1)
    point = (1 - a.sum(axis=0) / b.sum(axis=0)).mean()
    return interval(point, (1 - total_a[valid] / total_b[valid]).mean(axis=1))


def etf_results(panel, calibration):
    """Keep the original launch rows and competitor forecasts. Replace only the fixed forecasts."""
    fixed = calibration["fixed"]
    frames = {m: pd.read_csv(STUDY / f"forecasts_{m}.csv.gz", parse_dates=["date"]) for m in TARGETS}
    cal = pd.DatetimeIndex(sorted(set().union(*(set(f.date) for f in frames.values()))))
    weights = counts(len(cal), 20261222)
    rules = ["FIXED", "POOL", "EVT_POOL", "COND_POOL", "LOCAL60", "EVT_LOCAL60", "LOCAL12", "CONST", "SPX"]
    launches = {}
    for m, f in frames.items():
        check = panel[panel.market == m].set_index("origin").rv_iv.reindex(f.date)
        np.testing.assert_allclose(f.y, check, rtol=1e-10)
        launches[m] = pd.read_csv(STUDY / f"launch_{m}.csv.gz")
        for q in LEVELS:
            f[f"FIXED_{q}"] = fixed[q]

    def compare(k=None):
        names = rules if k is None else ["FIXED", "POOL", "CONST", "SPX", "LOCAL"]
        benchmark = "POOL" if k is None else "LOCAL"
        vectors = {name: [] for name in names}
        for m, f in frames.items():
            if k is None:
                rows = f
            else:
                selection = launches[m][launches[m].k == k]
                rows = f.iloc[selection.i].copy()
                for q in LEVELS:
                    rows[f"LOCAL_{q}"] = selection[f"LOCAL_{q}"].to_numpy()
            columns = [f"{name}_{q}" for name in names for q in LEVELS]
            rows = rows.dropna(subset=columns + ["y"])
            positions = cal.get_indexer(rows.date)
            for name in names:
                for q in LEVELS:
                    loss = pinball(rows.y.to_numpy(), rows[f"{name}_{q}"].to_numpy(), q)
                    vectors[name].append(np.bincount(positions, loss, minlength=len(cal)))
        base = np.column_stack(vectors[benchmark])
        out = {}
        for name in names:
            if name == benchmark:
                continue
            losses = np.column_stack(vectors[name])
            per_market = (1 - losses.sum(0) / base.sum(0)).reshape(-1, 2).mean(1)
            out[name] = dict(tail=relative_gain(losses, base, weights),
                             q95=relative_gain(losses[:, 1::2], base[:, 1::2], weights),
                             wins=int((per_market > 0).sum()))
        return out

    launch = {k: compare(k) for k in [3, 6, 12, 24, 36]}
    overall = compare()
    # Archived CONST is target-excluded. Reproducing it checks the original masks and weights.
    for study, filename in [(launch, "e1_joint.csv"), (overall, "e3_joint.csv")]:
        original = pd.read_csv(STUDY / filename, dtype={"taus": str})
        for row in original[original.rule == "CONST"].itertuples():
            if row.taus in ("tail", "0.95"):
                results = study[row.k] if hasattr(row, "k") else study
                key = "tail" if row.taus == "tail" else "q95"
                np.testing.assert_allclose(results["CONST"][key], [row.G, row.lo, row.hi], atol=1e-10)
    return dict(launch=launch, overall=overall)


def severity(panel, calibration):
    forecasts = pd.read_csv(RES / "es13_20261214T163348Z/t13_forecasts.csv.gz", parse_dates=["date"])
    actual = panel.set_index(["market", "origin"]).rv_iv
    np.testing.assert_allclose(forecasts.y, actual.loc[list(zip(forecasts.market, forecasts.date))], rtol=1e-10)
    v, e = calibration["fixed"][.95], calibration["tail_mean"]
    cal = pd.DatetimeIndex(sorted(forecasts.date.unique()))
    weights = counts(len(cal), 20261228)
    scores = {}
    for name in ["POOL", "LOCAL12", "LOCAL60"]:
        diff, n = [], []
        for _, g in forecasts.dropna(subset=[name+"_v", name+"_e"]).groupby("market"):
            positions = cal.get_indexer(g.date)
            score = fz0(g.y, g[name+"_v"], g[name+"_e"]) - fz0(g.y, v, e)
            diff.append(np.bincount(positions, score, minlength=len(cal)))
            n.append(np.bincount(positions, minlength=len(cal)))
        diff, n = np.column_stack(diff), np.column_stack(n)
        total = weights @ n
        valid = (total > 0).all(axis=1)
        scores[name] = interval((diff.sum(0)/n.sum(0)).mean(), ((weights @ diff)[valid]/total[valid]).mean(1))
    above = forecasts[forecasts.y > v]
    early = above.date.between("2020-01-15", "2020-03-31")
    return dict(scores=scores, n=len(forecasts), breaches=len(above), realized_mean=above.y.mean(),
                ratio=above.y.mean()/e, early_2020=int(early.sum()), early_share=above.y[early].sum()/above.y.sum())


def shared_blocks(dates, hits, length, seed):
    """Sample consecutive calendar bins. All markets in each bin receive the same weight."""
    dates = pd.Series(dates).reset_index(drop=True)
    frame = pd.DataFrame({"hit": np.asarray(hits, dtype=int), "date": dates})
    totals = frame.groupby("date").hit.agg(["sum", "size"])
    if isinstance(totals.index, pd.PeriodIndex):
        totals = totals.reindex(pd.period_range(totals.index.min(), totals.index.max(), freq="M"), fill_value=0)
    n = len(totals)
    starts = np.random.default_rng(seed).integers(n, size=(DRAWS, (n + length - 1) // length))
    lengths = np.full(starts.shape[1], length)
    lengths[-1] = n - length * (len(lengths) - 1)
    cumulative = np.vstack((np.zeros(2), np.tile(totals.to_numpy(), (2, 1)).cumsum(axis=0)))
    sampled = (cumulative[starts + lengths] - cumulative[starts]).sum(axis=1)
    return interval(frame.hit.mean(), sampled[:, 0] / sampled[:, 1])


def international(panel, fixed):
    previous = pd.read_csv(INTL / "per_market.csv").set_index("market")
    windows, resets = [], {}
    for m in EQUITY + CRYPTO:
        g = panel[panel.market == m].sort_values("origin")
        old = previous.loc[m]
        assert len(g) == old.n
        np.testing.assert_allclose(g.rv_iv.quantile(.95), old["own_q0.95"], rtol=1e-9)
        np.testing.assert_allclose((g.rv_iv <= fixed[.95]).mean(), old["cov_0.95"])
        np.testing.assert_allclose((g.rv_iv <= fixed[.90]).mean(), old["cov_0.9"])
        selected = g.iloc[nonoverlapping(g.origin.to_numpy(dtype="datetime64[D]"))].copy()
        selected["breach"] = selected.rv_iv > fixed[.95]
        assert len(selected) == old.n_nov
        assert selected.breach.sum() == round(old.n_nov * (1 - old["cov_nov_0.95"]))
        if m in EQUITY:
            windows.append(selected)
        # Start a synthetic local history after calibration, including for mature markets.
        post = g[g.origin >= "2017-01-01"]
        dates = post.origin.to_numpy(dtype="datetime64[D]")
        values = post.rv_iv.to_numpy()
        pairs = []
        for d, y in zip(dates, values):
            if d >= dates[0] + np.timedelta64(730, "D"):
                break
            past = values[dates + MATURITY < d]
            if len(past) >= MIN_OBS:
                pairs.append((y, *np.quantile(past, LEVELS)))
        obs, *local = np.asarray(pairs).T
        gains = [1 - pinball(obs, fixed[q], q).sum()/pinball(obs, pred, q).sum()
                 for pred, q in zip(local, LEVELS)]
        resets[m] = dict(start=str(dates[0]), n=len(obs), gain=float(np.mean(gains)), q95=gains[1])
    all_windows = pd.concat(windows)
    samples = {}
    for period, frame in [("all", all_windows), ("post", all_windows[all_windows.origin >= "2017-01-01"])]:
        months = frame.origin.dt.to_period("M")
        by_market = frame.groupby("market").breach.agg(["sum", "size"]).to_dict("index")
        bands = {b: shared_blocks(months, frame.breach, b, 20261215) for b in (3, 6, 12)}
        samples[period] = dict(n=len(frame), breaches=int(frame.breach.sum()), by_market=by_market, bands=bands)
    return dict(samples=samples, resets=resets)


def matched_smh(fixed):
    smh = pd.read_csv(HOLDOUT / "h2_smh.csv.gz").dropna(subset=["LOCAL_0.95"])
    return dict(n=len(smh), fixed_hits=int((smh.y <= fixed[.95]).sum()),
                local_hits=int((smh.y <= smh["LOCAL_0.95"]).sum()))


def coverage(panel, fixed):
    estimates = {}
    test = panel[panel.origin.between("2017-01-01", "2025-12-31") & panel.market.isin(US)]
    foreign = panel[(panel.origin >= "2017-01-01") & panel.market.isin(EQUITY + CRYPTO)]
    for m, g in pd.concat([test, foreign]).groupby("market"):
        estimates[m] = shared_blocks(g.origin, g.rv_iv <= fixed[.95], 126, 20261215)
    for name in ["h1_2026", "h2_smh", "h3_spx_1990_2004"]:
        g = pd.read_csv(HOLDOUT / (name + ".csv.gz"), parse_dates=["date"])
        np.testing.assert_allclose(g["FIXED_0.95"], fixed[.95])
        length = 126 if name.startswith("h3") else 63
        estimates[name] = shared_blocks(g.date, g.y <= fixed[.95], length, 20261215)
    return estimates


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export-panel", metavar="DATE", help="Rebuild from data_build, giving the international retrieval date")
    args = parser.parse_args()
    if args.export_panel:
        export_panel(args.export_panel)
    assert sha256(PANEL) == json.loads((HERE / "inputs.json").read_text())["panel_sha256"]
    panel = pd.read_csv(PANEL, parse_dates=["origin"], float_precision="round_trip")
    calibration = calibrate(panel)
    estimates = dict(calibration=calibration, coverage=coverage(panel, calibration["fixed"]),
                     matched_smh=matched_smh(calibration["fixed"]),
                     etfs=etf_results(panel, calibration), severity=severity(panel, calibration),
                     international=international(panel, calibration["fixed"]))
    save_json(HERE / "estimates.json", estimates)
    print("Replayed calibration, coverage, ETF launches, rule comparisons, severity and foreign markets.")


if __name__ == "__main__":
    main()
