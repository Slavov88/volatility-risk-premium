"""Test 7 (PREREG7.md): E1 launch study, E2 short variance-swap backtest, E3 stronger tail baselines.

Usage: python research/short_history_pooling/e123.py   (after build_panel.py and build_features.py)
Each run writes a new directory under results/; nothing is overwritten.
"""
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import genpareto

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pilot import (BLOCK, MATURITY, MIN_OBS, TAUS, TEST, block_indices, christoffersen, kupiec,  # noqa: E402
                   months_back, nonoverlapping, pinball, quantiles, sha256)
from pilot2 import TARGETS, load  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PANEL = HERE / "data_build/etf_panel.csv.gz"
FEATURES = HERE / "data_build/features.csv.gz"
SEED = 20261222
DRAWS = 1999
POOL_MONTHS = 60
CONST_END = np.datetime64("2016-11-30")
LAUNCHES = pd.date_range("2017-01-01", "2024-07-01", freq="6MS").values.astype("datetime64[D]")
KS = [3, 6, 12, 24, 36]
TAIL = [1, 2]
EVT_U = 0.8
EVT_MIN_EXC = 30
SIZE_FLOOR = 0.05
T0, T1 = np.datetime64(TEST[0]), np.datetime64(TEST[1])


def bounds(dates, t, months):
    return (np.searchsorted(dates, months_back(t, months), side="left"),
            np.searchsorted(dates, t - MATURITY, side="left"))


def evt_q(x):
    x = x[np.isfinite(x)]
    if len(x) < MIN_OBS:
        return np.full(len(TAUS), np.nan)
    u = np.quantile(x, EVT_U)
    exc = x[x > u] - u
    if len(exc) < EVT_MIN_EXC:
        return np.full(len(TAUS), np.nan)
    c, _, scale = genpareto.fit(exc, floc=0)
    out = np.full(len(TAUS), np.nan)
    for j in TAIL:
        out[j] = u + genpareto.ppf((TAUS[j] - EVT_U) / (1 - EVT_U), c, 0, scale)
    return out


def build(series, xs, m):
    dates, y = series[m]
    x = xs[m]
    pool = ["SPX"] + [p for p in TARGETS if p != m]
    keep = (dates >= T0) & (dates <= T1)
    d, yy, xt = dates[keep], y[keep], x[keep]
    n = len(d)
    R = {k: np.full((n, len(TAUS)), np.nan) for k in
         ["POOL", "SPX", "LOCAL60", "LOCAL12", "CONST", "EVT_LOCAL60", "EVT_POOL", "COND_POOL"]}
    cpool = np.concatenate([series[p][1][series[p][0] <= CONST_END] for p in pool])
    R["CONST"][:] = quantiles(cpool[np.isfinite(cpool)])
    month = None
    for i, t in enumerate(d):
        py, px = [], []
        for p in pool:
            lo, hi = bounds(series[p][0], t, POOL_MONTHS)
            py.append(series[p][1][lo:hi]); px.append(xs[p][lo:hi])
        py, px = np.concatenate(py), np.concatenate(px)
        ok = np.isfinite(py)
        py, px = py[ok], px[ok]
        R["POOL"][i] = quantiles(py)
        lo, hi = bounds(*series["SPX"][:1], t, POOL_MONTHS)
        R["SPX"][i] = quantiles(series["SPX"][1][lo:hi][np.isfinite(series["SPX"][1][lo:hi])])
        loc = {}
        for L in (60, 12):
            lo, hi = bounds(dates, t, L)
            v = y[lo:hi]
            loc[L] = v[np.isfinite(v)]
            R[f"LOCAL{L}"][i] = quantiles(loc[L])
        if np.isfinite(xt[i]):
            fx = np.isfinite(px)
            cut = np.quantile(px[fx], [1 / 3, 2 / 3])
            b = np.searchsorted(cut, xt[i])
            sel = py[fx][np.searchsorted(cut, px[fx]) == b]
            R["COND_POOL"][i] = quantiles(sel)
        mo = str(t)[:7]
        if mo != month:
            month, e_loc, e_pool = mo, evt_q(loc[60]), evt_q(py)
        R["EVT_LOCAL60"][i], R["EVT_POOL"][i] = e_loc, e_pool
    return dict(date=d, y=yy, R=R)


def launches(series, b, m):
    """E1: rows (date index into b, launch, k, local quantiles)."""
    dates, y = series[m]
    rows = []
    for D in LAUNCHES:
        end = (pd.Timestamp(D) + pd.DateOffset(months=12)).to_datetime64().astype("datetime64[D]")
        idx = np.where((b["date"] >= D) & (b["date"] < end))[0]
        for k in KS:
            start = months_back(D, k)
            lo = np.searchsorted(dates, start, side="left")
            for i in idx:
                hi = np.searchsorted(dates, b["date"][i] - MATURITY, side="left")
                v = y[lo:hi]
                v = v[np.isfinite(v)]
                if len(v) >= MIN_OBS:
                    rows.append((i, str(D), k, *np.quantile(v, TAUS)))
    return rows


def main():
    series = load()
    f = pd.read_csv(FEATURES, parse_dates=["origin"]).sort_values(["market", "origin"])
    f["x"] = f.logQ - f.groupby("market").logQ.transform(lambda s: s.rolling(252, min_periods=252).median())
    xs = {}
    for m, (dates, _) in series.items():
        g = f[f.market == m]
        xs[m] = pd.Series(g.x.values, index=g.origin.values.astype("datetime64[D]")).reindex(dates).values if len(g) else np.full(len(dates), np.nan)
    run = HERE / "results" / datetime.now(timezone.utc).strftime("e123_%Y%m%dT%H%M%SZ")
    run.mkdir(parents=True, exist_ok=False)

    B, L1 = {}, {}
    for m in TARGETS:
        B[m] = build(series, xs, m)
        L1[m] = launches(series, B[m], m)
        out = pd.DataFrame({"date": B[m]["date"], "y": B[m]["y"]})
        for k, q in B[m]["R"].items():
            for j, tau in enumerate(TAUS):
                out[f"{k}_{tau}"] = q[:, j]
        out.to_csv(run / f"forecasts_{m}.csv.gz", index=False)
        pd.DataFrame(L1[m], columns=["i", "launch", "k", *[f"LOCAL_{t}" for t in TAUS]]).to_csv(run / f"launch_{m}.csv.gz", index=False)
        print("built", m, len(B[m]["date"]), "launch rows", len(L1[m]), flush=True)

    cal = np.unique(np.concatenate([B[m]["date"] for m in TARGETS]))
    N = len(cal)
    idx = block_indices(N, DRAWS, np.random.default_rng(SEED))
    counts = np.stack([np.bincount(r, minlength=N) for r in idx])

    def joint(SA, SB, js):
        pt = np.mean([1 - SA[m, j] / SB[m, j] for m in TARGETS for j in js])
        bt = np.mean([1 - (counts @ SA["v", m, j]) / (counts @ SB["v", m, j]) for m in TARGETS for j in js], axis=0)
        return pt, np.quantile(bt, .025), np.quantile(bt, .975)

    def totals(per_target):  # per_target[m][j] = calendar loss vector
        S = {}
        for m in TARGETS:
            for j in range(len(TAUS)):
                S["v", m, j] = per_target[m][j]
                S[m, j] = per_target[m][j].sum()
        return S

    # ---------------- E1 ----------------
    e1, e1_per = [], []
    for k in KS:
        vec = {r: {m: [np.zeros(N) for _ in TAUS] for m in TARGETS} for r in ("LOCAL", "POOL", "SPX", "CONST")}
        for m in TARGETS:
            df = pd.DataFrame(L1[m], columns=["i", "launch", "k", *range(len(TAUS))])
            df = df[df.k == k]
            i = df.i.values.astype(int)
            pos = np.searchsorted(cal, B[m]["date"][i])
            y = B[m]["y"][i]
            for j, tau in enumerate(TAUS):
                qs = {"LOCAL": df[j].values, "POOL": B[m]["R"]["POOL"][i, j], "SPX": B[m]["R"]["SPX"][i, j],
                      "CONST": B[m]["R"]["CONST"][i, j]}
                ok = np.isfinite(np.column_stack(list(qs.values()))).all(1)
                for r, q in qs.items():
                    np.add.at(vec[r][m][j], pos[ok], pinball(y[ok], q[ok], tau))
        S = {r: totals(vec[r]) for r in vec}
        for a in ("POOL", "SPX", "CONST"):
            for js, lab in ((TAIL, "tail"), ([1], "0.90"), ([2], "0.95"), ([0], "0.50")):
                g, lo, hi = joint(S[a], S["LOCAL"], js)
                e1.append(dict(k=k, rule=a, vs="LOCAL_k", taus=lab, G=g, lo=lo, hi=hi))
            for m in TARGETS:
                e1_per.append(dict(k=k, rule=a, market=m, G_tail=np.mean([1 - S[a][m, j] / S["LOCAL"][m, j] for j in TAIL]),
                                   n_scored=int((vec["LOCAL"][m][1] > 0).sum())))
    e1, e1_per = pd.DataFrame(e1), pd.DataFrame(e1_per)
    e1.to_csv(run / "e1_joint.csv", index=False)
    e1_per.to_csv(run / "e1_per_target.csv", index=False)
    pos_counts = {k: int((e1_per[(e1_per.k == k) & (e1_per.rule == "POOL")].G_tail > 0).sum()) for k in KS}
    tail1 = e1[(e1.rule == "POOL") & (e1.taus == "tail")].set_index("k")
    if any(9 - pos_counts[k] >= 6 for k in (3, 6, 12)):
        v1 = "KILL"
    elif all(tail1.loc[k, "lo"] > 0 and pos_counts[k] >= 5 for k in (3, 6, 12)):
        v1 = "PASS"
    else:
        v1 = "INCONCLUSIVE"

    # ---------------- E2 and E3: common scored origins ----------------
    rules = list(B[TARGETS[0]]["R"].keys())
    e2, e2_size, vec = [], [], {r: {m: [np.zeros(N) for _ in TAUS] for m in TARGETS} for r in rules}
    for m in TARGETS:
        b = B[m]
        ok = np.ones(len(b["date"]), bool)
        for r in rules:
            ok &= np.isfinite(b["R"][r][:, TAIL]).all(1)
        pos = np.searchsorted(cal, b["date"][ok])
        y = b["y"][ok]
        nov = nonoverlapping(b["date"][ok])
        for r in rules:
            q = b["R"][r][ok]
            for j, tau in enumerate(TAUS):
                if np.isfinite(q[:, j]).all():
                    vec[r][m][j][pos] = pinball(y, q[:, j], tau)
            for j in TAIL:
                exc = y > q[:, j]
                over = y[exc] / q[exc, j] - 1
                e2.append(dict(market=m, rule=r, tau=TAUS[j], n=int(ok.sum()), exceed_rate=exc.mean(),
                               kupiec_p=kupiec(~exc[nov], TAUS[j]), christoffersen_p=christoffersen(~exc[nov]),
                               n_nonoverlap=len(nov), mean_overshoot=over.mean() if len(over) else np.nan,
                               max_overshoot=over.max() if len(over) else np.nan,
                               median_limit=np.median(q[:, j]), min_limit=q[:, j].min(), max_limit=q[:, j].max()))
            pnl = ((1 - y) / np.maximum(q[:, 2] - 1, SIZE_FLOOR))[nov]
            e2_size.append(dict(market=m, rule=r, n_windows=len(nov), breach_rate=(pnl < -1).mean(), worst=pnl.min(),
                                mean_pnl=pnl.mean(), mean_over_sd=pnl.mean() / pnl.std(ddof=1),
                                floor_binding=float((q[nov, 2] - 1 < SIZE_FLOOR).mean())))
    e2, e2_size = pd.DataFrame(e2), pd.DataFrame(e2_size)
    e2.to_csv(run / "e2_backtest.csv", index=False)
    e2_size.to_csv(run / "e2_sizing.csv", index=False)
    p95 = e2[(e2.rule == "POOL") & (e2.tau == 0.95)]
    fails = int(((p95.kupiec_p < 0.05) | (p95.christoffersen_p < 0.05)).sum())
    v2 = "KILL" if fails >= 3 else "PASS"

    S = {r: totals(vec[r]) for r in rules}
    e3 = []
    for r in rules:
        if r == "POOL":
            continue
        for js, lab in ((TAIL, "tail"), ([1], "0.90"), ([2], "0.95"), ([0], "0.50")):
            if lab == "0.50" and r.startswith("EVT"):
                continue
            g, lo, hi = joint(S[r], S["POOL"], js)
            e3.append(dict(rule=r, vs="POOL", taus=lab, G=g, lo=lo, hi=hi))
    e3 = pd.DataFrame(e3)
    e3.to_csv(run / "e3_joint.csv", index=False)
    e3_per = pd.DataFrame([dict(rule=r, market=m, G_tail=np.mean([1 - S[r][m, j] / S["POOL"][m, j] for j in TAIL]))
                           for r in rules if r != "POOL" for m in TARGETS])
    e3_per.to_csv(run / "e3_per_target.csv", index=False)
    ch = e3[(e3.taus == "tail") & e3.rule.isin(["EVT_LOCAL60", "EVT_POOL", "COND_POOL", "CONST"])]
    if ((ch.G > 0.02) & (ch.lo > 0)).any():
        v3 = "SWITCH"
    elif not (ch.lo > 0).any():
        v3 = "POOL HOLDS"
    else:
        v3 = "MIXED"

    verdict = dict(E1=v1, E1_pool_positive_targets=pos_counts, E2=v2, E2_pool95_failing_targets=fails, E3=v3)
    (run / "verdict.json").write_text(json.dumps(verdict, indent=1))
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()  # noqa: E731
    manifest = dict(
        command=" ".join([Path(sys.executable).name] + sys.argv), commit=git("rev-parse", "HEAD"),
        worktree_dirty=bool(git("status", "--porcelain")), utc=datetime.now(timezone.utc).isoformat(),
        seed=SEED, draws=DRAWS, block=BLOCK, min_obs=MIN_OBS, taus=TAUS.tolist(), ks=KS,
        launches=[str(x) for x in LAUNCHES], evt_u=EVT_U, evt_min_exc=EVT_MIN_EXC, size_floor=SIZE_FLOOR,
        const_end=str(CONST_END), calendar_days=int(N), targets=TARGETS,
        python=sys.version, platform=platform.platform(), processor=platform.processor(),
        numpy=np.__version__, pandas=pd.__version__, scipy=__import__("scipy").__version__,
        panel_sha256=sha256(PANEL), features_sha256=sha256(FEATURES), prereg7_sha256=sha256(HERE / "PREREG7.md"),
        script_sha256=sha256(Path(__file__)), pilot_sha256=sha256(HERE / "pilot.py"), pilot2_sha256=sha256(HERE / "pilot2.py"))
    (run / "manifest.json").write_text(json.dumps(manifest, indent=1))
    pd.set_option("display.width", 200)
    print(e1[e1.taus == "tail"].round(4).to_string(index=False))
    print(e3.round(4).to_string(index=False))
    print(e2_size.groupby("rule")[["breach_rate", "worst", "mean_pnl", "mean_over_sd"]].mean().round(3))
    print("RUN", run)
    print("VERDICT", json.dumps(verdict))


if __name__ == "__main__":
    main()
