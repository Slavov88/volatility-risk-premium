"""Test 8 (PREREG8.md): is the fixed pooled tail multiplier stable across periods?

Usage: python research/short_history_pooling/stability8.py   (after build_panel.py)
Each run writes a new directory under results/; nothing is overwritten.

Random draws use one generator (seed 20261223) in this fixed order: training calendar A, training calendar B,
then scoring calendars P0, P1, P2.
"""
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pilot import BLOCK, MATURITY, MIN_OBS, TAUS, block_indices, months_back, pinball, quantiles, sha256  # noqa: E402
from pilot2 import TARGETS, load  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PANEL = HERE / "data_build/etf_panel.csv.gz"
SEED = 20261223
DRAWS = 1999
POOL_MONTHS = 60
D = np.datetime64
TRAIN = {"CONST_A": (D("2005-01-01"), D("2010-11-30")), "CONST_B": (D("2011-01-01"), D("2016-11-30")),
         "CONST_AB": (D("2005-01-01"), D("2016-11-30"))}
PERIODS = {"P0": (D("2006-01-01"), D("2010-12-31")), "P1": (D("2011-01-01"), D("2016-12-31")),
           "P2": (D("2017-01-01"), D("2025-12-31"))}
P0_TARGETS = ["TLT", "EFA", "GLD", "USO"]
RULES = {"P0": ["CONST_A", "CONST_B", "CONST_AB", "POOL", "LOCAL12"],
         "P1": ["CONST_A", "CONST_B", "CONST_AB", "POOL", "LOCAL12"],
         "P2": ["CONST_A", "CONST_B", "CONST_AB", "POOL", "LOCAL12"]}
# Pairs (A, B) for G(A vs B); in-sample constants are reported but flagged.
PAIRS = {"P0": [("CONST_B", "POOL"), ("CONST_B", "LOCAL12"), ("POOL", "LOCAL12")],
         "P1": [("CONST_A", "POOL"), ("CONST_B", "POOL"), ("CONST_AB", "POOL"), ("CONST_A", "CONST_B"),
                ("CONST_A", "LOCAL12"), ("POOL", "LOCAL12")],
         "P2": [("CONST_A", "POOL"), ("CONST_B", "POOL"), ("CONST_AB", "POOL"), ("CONST_A", "CONST_B"),
                ("CONST_A", "LOCAL12"), ("CONST_B", "LOCAL12"), ("CONST_AB", "LOCAL12"), ("POOL", "LOCAL12")]}
IN_SAMPLE = {"P0": {"CONST_A", "CONST_AB"}, "P1": {"CONST_B", "CONST_AB"}, "P2": set()}
TAIL = [1, 2]


def span(dates, a, b):
    return (dates >= a) & (dates <= b)


def pooled_values(series, names, a, b):
    vals, dts = [], []
    for p in names:
        dd, y = series[p]
        k = span(dd, a, b) & np.isfinite(y)
        vals.append(y[k]); dts.append(dd[k])
    return np.concatenate(vals), np.concatenate(dts)


def weighted_quantiles(v, w, taus, chunk=200):
    """Inverted empirical CDF with integer weights: smallest v with cumulative weight >= tau * total.
    Processed in chunks of draws to bound memory."""
    o = np.argsort(v)
    vs = v[o]
    out = np.empty((w.shape[0], len(taus)))
    for s0 in range(0, w.shape[0], chunk):
        cw = np.cumsum(w[s0:s0 + chunk][:, o], axis=1)
        tot = cw[:, -1:]
        for j, tau in enumerate(taus):
            out[s0:s0 + chunk, j] = vs[np.argmax(cw >= tau * tot, axis=1)]
    return out


def main():
    series = load()
    run = HERE / "results" / datetime.now(timezone.utc).strftime("stab8_%Y%m%dT%H%M%SZ")
    run.mkdir(parents=True, exist_ok=False)
    rng = np.random.default_rng(SEED)
    all10 = ["SPX"] + TARGETS

    # ---- constants over all ten series, with block-bootstrap interval for c_A - c_B ----
    boot = {}
    const_rows = []
    for name in ("CONST_A", "CONST_B"):
        v, dts = pooled_values(series, all10, *TRAIN[name])
        cal, pos = np.unique(dts, return_inverse=True)
        idx = block_indices(len(cal), DRAWS, rng)
        counts = np.stack([np.bincount(r, minlength=len(cal)) for r in idx])
        boot[name] = np.vstack([weighted_quantiles(v, counts[s0:s0 + 200][:, pos], TAUS) for s0 in range(0, DRAWS, 200)])
        q = np.quantile(v, TAUS)
        wq = weighted_quantiles(v, np.ones((1, len(v)), int), TAUS)[0]
        for j, tau in enumerate(TAUS):
            const_rows.append(dict(constant=name, tau=tau, n_obs=len(v), n_dates=len(cal), c=q[j], c_inverted_cdf=wq[j],
                                   lo=np.quantile(boot[name][:, j], .025), hi=np.quantile(boot[name][:, j], .975)))
    v, _ = pooled_values(series, all10, *TRAIN["CONST_AB"])
    for j, tau in enumerate(TAUS):
        const_rows.append(dict(constant="CONST_AB", tau=tau, n_obs=len(v), c=np.quantile(v, tau)))
    consts = pd.DataFrame(const_rows)
    diff = []
    for j, tau in enumerate(TAUS):
        cA = consts[(consts.constant == "CONST_A") & (consts.tau == tau)].c.item()
        cB = consts[(consts.constant == "CONST_B") & (consts.tau == tau)].c.item()
        d = boot["CONST_A"][:, j] - boot["CONST_B"][:, j]
        r = d / boot["CONST_B"][:, j]
        diff.append(dict(tau=tau, c_A=cA, c_B=cB, diff=cA - cB, diff_lo=np.quantile(d, .025), diff_hi=np.quantile(d, .975),
                         rel=(cA - cB) / cB, rel_lo=np.quantile(r, .025), rel_hi=np.quantile(r, .975)))
    diff = pd.DataFrame(diff)
    consts.to_csv(run / "constants_all10.csv", index=False)
    diff.to_csv(run / "constant_difference.csv", index=False)

    # per-training-period composition and S&P 500 own quantiles
    comp = {name: {p: int((span(series[p][0], *TRAIN[name]) & np.isfinite(series[p][1])).sum()) for p in all10}
            for name in TRAIN}
    spx = []
    for lab, (a, b) in {"2005-2010": TRAIN["CONST_A"], "2011-2016": TRAIN["CONST_B"], "2017-2025": PERIODS["P2"]}.items():
        dd, y = series["SPX"]
        k = span(dd, a, b) & np.isfinite(y)
        spx.append(dict(period=lab, n=int(k.sum()), **{f"q{t}": x for t, x in zip(TAUS, np.quantile(y[k], TAUS))},
                        log_q95_over_q50=float(np.log(np.quantile(y[k], .95) / np.quantile(y[k], .5)))))
    pd.DataFrame(spx).to_csv(run / "spx_own_quantiles.csv", index=False)

    # ---- per-target forecasts ----
    targets_by_period = {"P0": P0_TARGETS, "P1": TARGETS, "P2": TARGETS}
    fc = {}
    for m in TARGETS:
        dates, y = series[m]
        pool = ["SPX"] + [p for p in TARGETS if p != m]
        c = {name: quantiles(pooled_values(series, pool, *TRAIN[name])[0]) for name in TRAIN}
        keep = span(dates, PERIODS["P0"][0], PERIODS["P2"][1])
        d, yy = dates[keep], y[keep]
        R = {k: np.full((len(d), len(TAUS)), np.nan) for k in ["CONST_A", "CONST_B", "CONST_AB", "POOL", "LOCAL12"]}
        for name in TRAIN:
            R[name][:] = c[name]
        for i, t in enumerate(d):
            py = []
            for p in pool:
                pd_, pv = series[p]
                lo = np.searchsorted(pd_, months_back(t, POOL_MONTHS), side="left")
                hi = np.searchsorted(pd_, t - MATURITY, side="left")
                py.append(pv[lo:hi])
            py = np.concatenate(py)
            R["POOL"][i] = quantiles(py[np.isfinite(py)])
            lo = np.searchsorted(dates, months_back(t, 12), side="left")
            hi = np.searchsorted(dates, t - MATURITY, side="left")
            v = y[lo:hi]
            R["LOCAL12"][i] = quantiles(v[np.isfinite(v)])
        fc[m] = dict(date=d, y=yy, R=R)
        out = pd.DataFrame({"date": d, "y": yy})
        for k, q in R.items():
            for j, tau in enumerate(TAUS):
                out[f"{k}_{tau}"] = q[:, j]
        out.to_csv(run / f"forecasts_{m}.csv.gz", index=False)
        print("built", m, len(d), flush=True)

    # ---- scoring ----
    joint_rows, per_rows, cov_rows, n_rows = [], [], [], []
    for per, (a, b) in PERIODS.items():
        tg, rules = targets_by_period[per], RULES[per]
        masks = {}
        for m in tg:
            f = fc[m]
            ok = span(f["date"], a, b) & np.isfinite(f["y"])
            for r in rules:
                ok &= np.isfinite(f["R"][r]).all(1)
            masks[m] = ok
        cal = np.unique(np.concatenate([fc[m]["date"][masks[m]] for m in tg]))
        N = len(cal)
        idx = block_indices(N, DRAWS, rng)
        counts = np.stack([np.bincount(r, minlength=N) for r in idx])
        S, SB = {}, {}
        for m in tg:
            f, ok = fc[m], masks[m]
            pos = np.searchsorted(cal, f["date"][ok])
            y = f["y"][ok]
            n_rows.append(dict(period=per, market=m, n=int(ok.sum()),
                               first=str(f["date"][ok].min()) if ok.any() else None,
                               last=str(f["date"][ok].max()) if ok.any() else None))
            for r in rules:
                for j, tau in enumerate(TAUS):
                    vec = np.zeros(N)
                    vec[pos] = pinball(y, f["R"][r][ok, j], tau)
                    S[r, m, j] = vec.sum()
                    SB[r, m, j] = counts @ vec
                    cov_rows.append(dict(period=per, market=m, rule=r, tau=tau, n=int(ok.sum()),
                                         coverage=float((y <= f["R"][r][ok, j]).mean())))
        for A, B in PAIRS[per]:
            for js, lab in ((TAIL, "tail"), ([1], "0.90"), ([2], "0.95"), ([0], "0.50")):
                pt = np.mean([1 - S[A, m, j] / S[B, m, j] for m in tg for j in js])
                # Draws in which a target has no resampled scored date give 0/0; they are dropped (count reported).
                with np.errstate(invalid="ignore", divide="ignore"):
                    bt = np.mean([1 - SB[A, m, j] / SB[B, m, j] for m in tg for j in js], axis=0)
                good = np.isfinite(bt)
                joint_rows.append(dict(period=per, A=A, B=B, taus=lab, in_sample=bool({A, B} & IN_SAMPLE[per]),
                                       G=pt, lo=np.quantile(bt[good], .025), hi=np.quantile(bt[good], .975),
                                       draws_used=int(good.sum()), calendar_days=N))
            for m in tg:
                per_rows.append(dict(period=per, A=A, B=B, market=m,
                                     G_tail=np.mean([1 - S[A, m, j] / S[B, m, j] for j in TAIL]),
                                     G_095=1 - S[A, m, 2] / S[B, m, 2]))
    joint = pd.DataFrame(joint_rows)
    joint.to_csv(run / "joint.csv", index=False)
    pd.DataFrame(per_rows).to_csv(run / "per_target.csv", index=False)
    cov = pd.DataFrame(cov_rows)
    cov.to_csv(run / "coverage.csv", index=False)
    pd.DataFrame(n_rows).to_csv(run / "scored_counts.csv", index=False)

    # ---- verdict (P2) ----
    p2 = joint[(joint.period == "P2") & (joint.taus == "tail") & (joint.B == "POOL")].set_index("A")
    rel95 = diff[diff.tau == 0.95].rel.item()
    gA, gB = p2.loc["CONST_A"], p2.loc["CONST_B"]
    unstable = any(g.G < -0.02 and g.hi < 0 for g in (gA, gB))
    stable = (gA.hi >= 0) and (gB.hi >= 0) and abs(rel95) < 0.10
    verdict = "UNSTABLE" if unstable else ("STABLE" if stable else "MIXED")
    out = dict(verdict=verdict, rel_diff_c95=rel95, G_CONST_A_vs_POOL_P2=[gA.G, gA.lo, gA.hi],
               G_CONST_B_vs_POOL_P2=[gB.G, gB.lo, gB.hi], training_composition=comp)
    (run / "verdict.json").write_text(json.dumps(out, indent=1))

    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()  # noqa: E731
    manifest = dict(
        command=" ".join([Path(sys.executable).name] + sys.argv), commit=git("rev-parse", "HEAD"),
        worktree_dirty=bool(git("status", "--porcelain")), utc=datetime.now(timezone.utc).isoformat(),
        seed=SEED, draws=DRAWS, block=BLOCK, min_obs=MIN_OBS, taus=TAUS.tolist(), pool_months=POOL_MONTHS,
        train={k: [str(x) for x in v] for k, v in TRAIN.items()}, periods={k: [str(x) for x in v] for k, v in PERIODS.items()},
        p0_targets=P0_TARGETS, targets=TARGETS,
        weighting_note="bootstrap constants use an inverted empirical CDF with integer block-bootstrap date counts as weights; point constants use numpy linear interpolation",
        python=sys.version, platform=platform.platform(), processor=platform.processor(),
        numpy=np.__version__, pandas=pd.__version__,
        panel_sha256=sha256(PANEL), prereg8_sha256=sha256(HERE / "PREREG8.md"), script_sha256=sha256(Path(__file__)),
        pilot_sha256=sha256(HERE / "pilot.py"), pilot2_sha256=sha256(HERE / "pilot2.py"))
    (run / "manifest.json").write_text(json.dumps(manifest, indent=1))
    pd.set_option("display.width", 200)
    print(consts.round(4).to_string(index=False))
    print(diff.round(4).to_string(index=False))
    print(pd.DataFrame(spx).round(3).to_string(index=False))
    print(joint[joint.taus.isin(["tail", "0.95"])].round(4).to_string(index=False))
    print(cov[cov.tau > .5].groupby(["period", "rule", "tau"]).coverage.mean().unstack().round(3))
    print("RUN", run)
    print("VERDICT", json.dumps({k: v for k, v in out.items() if k != "training_composition"}))


if __name__ == "__main__":
    main()
