"""Tests 13 and 14 (PREREG13.md): expected shortfall of short variance swaps; asset-class universality.

Usage: python research/short_history_pooling/es13.py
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
from pilot import MATURITY, block_indices, months_back, pinball, sha256  # noqa: E402
from pilot2 import TARGETS, load  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SERIES = ["SPX", *TARGETS]
TRAIN_END = np.datetime64("2016-11-30")
T0, T1 = np.datetime64("2017-01-01"), np.datetime64("2025-12-31")
ALPHA, DRAWS = 0.05, 1999
GROUPS = {"EQUITY": ["SPX", "EWZ", "EEM", "EFA", "FXI"], "COMMODITY": ["GLD", "SLV", "USO", "GDX"], "BOND": ["TLT"]}


def ve(x, min_exc=5):
    x = x[np.isfinite(x)]
    if len(x) < 20:
        return np.nan, np.nan
    v = np.quantile(x, 1 - ALPHA)
    tail = x[x > v]
    return (v, tail.mean()) if len(tail) >= min_exc else (np.nan, np.nan)


def fz0(y, v, e):
    x, vx, ex = -y, -v, -e
    return -((x <= vx) * (vx - x)) / (ALPHA * ex) + vx / ex + np.log(-ex) - 1


def win(dates, vals, t, months):
    lo = np.searchsorted(dates, months_back(t, months), side="left")
    hi = np.searchsorted(dates, t - MATURITY, side="left")
    return vals[lo:hi]


def test13(series, run):
    rng = np.random.default_rng(20261228)
    train = np.concatenate([series[m][1][series[m][0] <= TRAIN_END] for m in SERIES])
    fv, fe = ve(train)
    rows = []
    for m in SERIES:
        d, y = series[m]
        pool = [p for p in SERIES if p != m]
        for t, yt in zip(d[(d >= T0) & (d <= T1)], y[(d >= T0) & (d <= T1)]):
            r = dict(market=m, date=t, y=yt, FIXED_v=fv, FIXED_e=fe)
            r["POOL_v"], r["POOL_e"] = ve(np.concatenate([win(*series[p], t, 60) for p in pool]))
            r["LOCAL12_v"], r["LOCAL12_e"] = ve(win(d, y, t, 12))
            r["LOCAL60_v"], r["LOCAL60_e"] = ve(win(d, y, t, 60))
            rows.append(r)
        print("13 built", m, flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(run / "t13_forecasts.csv.gz", index=False)
    cal = np.unique(df.date.values); pos = np.searchsorted(cal, df.date.values)
    counts = np.stack([np.bincount(r, minlength=len(cal)) for r in block_indices(len(cal), DRAWS, rng)])
    rules = ["FIXED", "POOL", "LOCAL12", "LOCAL60"]
    for r_ in rules:
        df[f"{r_}_fz"] = fz0(df.y.values, df[f"{r_}_v"].values, df[f"{r_}_e"].values)
    out = {"fixed_v": fv, "fixed_e": fe, "comparisons": {}, "calibration": {}}
    for b in ["POOL", "LOCAL12", "LOCAL60"]:
        ok = np.isfinite(df[["FIXED_fz", f"{b}_fz"]].values).all(1)
        pts, bts = [], []
        for m in SERIES:
            sel = ok & (df.market == m).values
            if not sel.any():
                continue
            va, vb, n = np.zeros(len(cal)), np.zeros(len(cal)), np.zeros(len(cal))
            np.add.at(va, pos[sel], df.FIXED_fz.values[sel]); np.add.at(vb, pos[sel], df[f"{b}_fz"].values[sel])
            np.add.at(n, pos[sel], 1)
            pts.append((vb.sum() - va.sum()) / n.sum())
            cn = counts @ n
            with np.errstate(invalid="ignore", divide="ignore"):
                bts.append(((counts @ vb) - (counts @ va)) / cn)
        bt = np.nanmean(np.stack(bts), axis=0)
        out["comparisons"][f"FIXED_vs_{b}"] = dict(D=float(np.mean(pts)), lo=float(np.nanquantile(bt, .025)),
                                                   hi=float(np.nanquantile(bt, .975)), n=int(ok.sum()))
    for r_ in rules:
        ok = np.isfinite(df[f"{r_}_fz"].values)
        exc = ok & (df.y.values > df[f"{r_}_v"].values)
        out["calibration"][r_] = dict(n=int(ok.sum()), exceed_rate=float(exc.sum() / ok.sum()),
                                      es_ratio=float(df.y.values[exc].mean() / df[f"{r_}_e"].values[exc].mean()),
                                      mean_fz=float(df[f"{r_}_fz"].values[ok].mean()))
    c = out["comparisons"]
    out["verdict"] = "PASS" if c["FIXED_vs_LOCAL12"]["lo"] > 0 and c["FIXED_vs_POOL"]["hi"] >= 0 else "FAIL"
    return out


def wq(vals, pos, idx, ncal, q):
    o = np.argsort(vals); v, p = vals[o], pos[o]
    res = []
    for c in range(0, len(idx), 100):
        W = np.stack([np.bincount(r, minlength=ncal) for r in idx[c:c + 100]]).astype(np.float32)[:, p]
        cw = np.cumsum(W, axis=1)
        res.append(v[(cw >= q * cw[:, -1:]).argmax(axis=1)])
    return np.concatenate(res)


def test14(series):
    rng = np.random.default_rng(20261229)
    tr = pd.concat([pd.DataFrame(dict(market=m, date=series[m][0], y=series[m][1])) for m in SERIES])
    tr = tr[np.isfinite(tr.y)]
    train, test = tr[tr.date <= TRAIN_END], tr[(tr.date >= T0) & (tr.date <= T1)].reset_index(drop=True)
    grp = {m: g for g, ms in GROUPS.items() for m in ms}
    train = train.assign(g=train.market.map(grp)); test = test.assign(g=test.market.map(grp))
    c = {g: {t: float(np.quantile(train.y[train.g == g], t)) for t in (0.90, 0.95)} for g in GROUPS}
    c["ALL"] = {t: float(np.quantile(train.y, t)) for t in (0.90, 0.95)}
    # training-difference intervals
    cal = np.unique(train.date.values); pos = np.searchsorted(cal, train.date.values)
    idx = block_indices(len(cal), 999, rng)
    boot = {g: wq(train.y.values[(train.g == g).values], pos[(train.g == g).values], idx, len(cal), 0.95) for g in GROUPS}
    diffs = {}
    gl = list(GROUPS)
    for i in range(3):
        for j in range(i + 1, 3):
            a, b = gl[i], gl[j]
            diffs[f"{a}-{b}"] = [c[a][0.95] - c[b][0.95], *np.quantile(boot[a] - boot[b], [.025, .975]).tolist()]
    # cross-application on the test period
    tcal = np.unique(test.date.values); tpos = np.searchsorted(tcal, test.date.values)
    counts = np.stack([np.bincount(r, minlength=len(tcal)) for r in block_indices(len(tcal), DRAWS, rng)])
    cross = {}
    for g in GROUPS:
        for s in [*GROUPS, "ALL"]:
            if s == g:
                continue
            pts, bts, cov = [], [], []
            for m in GROUPS[g]:
                sel = (test.market == m).values
                for t in (0.90, 0.95):
                    vo, vs = np.zeros(len(tcal)), np.zeros(len(tcal))
                    np.add.at(vo, tpos[sel], pinball(test.y.values[sel], c[g][t], t))
                    np.add.at(vs, tpos[sel], pinball(test.y.values[sel], c[s][t], t))
                    pts.append(1 - vs.sum() / vo.sum())
                    with np.errstate(invalid="ignore", divide="ignore"):
                        bts.append(1 - (counts @ vs) / (counts @ vo))
            bt = np.nanmean(np.stack(bts), axis=0)
            cross[f"{s}_on_{g}"] = [float(np.mean(pts)), *np.nanquantile(bt, [.025, .975]).tolist()]
    coverage = {g: {t: {s: float((test.y[test.g == g] <= c[s][t]).mean()) for s in [*GROUPS, "ALL"]} for t in (0.90, 0.95)}
                for g in GROUPS}
    univ = all(d[1] <= 0 <= d[2] for d in diffs.values()) and all(v[2] >= 0 for v in cross.values())
    return dict(verdict="UNIVERSAL" if univ else "GROUP-SPECIFIC", constants=c, train_diff_c95=diffs,
                cross_application=cross, coverage=coverage)


def main():
    run = HERE / "results" / datetime.now(timezone.utc).strftime("es13_%Y%m%dT%H%M%SZ")
    run.mkdir(parents=True, exist_ok=False)
    series = load()
    out = dict(test14=test14(series))
    print(json.dumps(out, indent=1, default=float), flush=True)
    out["test13"] = test13(series, run)
    (run / "results.json").write_text(json.dumps(out, indent=1, default=float))
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()  # noqa: E731
    (run / "manifest.json").write_text(json.dumps(dict(
        command=" ".join([Path(sys.executable).name] + sys.argv), commit=git("rev-parse", "HEAD"),
        worktree_dirty=bool(git("status", "--porcelain")), utc=datetime.now(timezone.utc).isoformat(),
        seeds=[20261228, 20261229], draws=DRAWS, block=126, python=sys.version, platform=platform.platform(),
        numpy=np.__version__, pandas=pd.__version__, prereg13_sha256=sha256(HERE / "PREREG13.md"),
        script_sha256=sha256(Path(__file__)), panel_sha256=sha256(HERE / "data_build/etf_panel.csv.gz")), indent=1))
    print(json.dumps(out["test13"], indent=1, default=float))
    print("RUN", run)


if __name__ == "__main__":
    main()
