"""Test 12 (PREREG12.md): the frozen fixed limit on 2026, on SMH (new market) and on the S&P 500 in 1990-2004.

Usage: python research/short_history_pooling/holdout12.py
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
from pilot import MIN_OBS, kupiec, nonoverlapping, pinball, sha256, window  # noqa: E402
from pilot2 import TARGETS, load  # noqa: E402
from joint_tail import spx_long  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SEED, DRAWS, BLOCK = 20261227, 1999, 63
FIXED = {0.90: 1.3708400829660639, 0.95: 1.7847582164158555}
TAUS = (0.90, 0.95)


def q(x, t):
    x = x[np.isfinite(x)]
    return np.quantile(x, t) if len(x) >= MIN_OBS else np.nan


def blocks(n, rng):
    nb = int(np.ceil(n / BLOCK))
    s = rng.integers(0, n, size=(DRAWS, nb))
    return ((s[:, :, None] + np.arange(BLOCK)) % n).reshape(DRAWS, -1)[:, :n]


def forecasts(series, m, a, b, local_months, pool_names):
    dates, y = series[m]
    keep = (dates >= np.datetime64(a)) & (dates <= np.datetime64(b))
    rows = []
    for t, yt in zip(dates[keep], y[keep]):
        r = dict(market=m, date=t, y=yt)
        if pool_names:
            pool = np.concatenate([window(*series[p], t, 60)[0] for p in pool_names])
        loc = window(dates, y, t, local_months)[0] if local_months else y[(dates + np.timedelta64(30, "D") < t)]
        for tau in TAUS:
            r[f"FIXED_{tau}"] = FIXED[tau]
            r[f"POOL_{tau}"] = q(pool, tau) if pool_names else np.nan
            r[f"LOCAL_{tau}"] = q(loc, tau)
        rows.append(r)
    return pd.DataFrame(rows)


def evaluate(df, name, rng, comps):
    out = dict(holdout=name, n=int(len(df)), series=sorted(df.market.unique().tolist()))
    for tau in TAUS:
        hits, nov_hits = [], []
        for m, g in df.groupby("market"):
            h = (g.y <= g[f"FIXED_{tau}"]).values
            hits.append(h); nov_hits.append(h[nonoverlapping(g.date.values)])
        h, hn = np.concatenate(hits), np.concatenate(nov_hits)
        out[f"cov_{tau}"] = float(h.mean()); out[f"cov_nov_{tau}"] = float(hn.mean())
        out[f"n_nov_{tau}"] = int(len(hn)); out[f"kupiec_p_{tau}"] = float(kupiec(hn, tau))
        out[f"max_overshoot_{tau}"] = float((df.y / df[f"FIXED_{tau}"]).max() - 1)
    cal = np.unique(df.date.values)
    pos = np.searchsorted(cal, df.date.values)
    counts = np.stack([np.bincount(r, minlength=len(cal)) for r in blocks(len(cal), rng)])
    for c in comps:
        ok = np.isfinite(df[[f"{c}_{t}" for t in TAUS]].values).all(1)
        pts, bts = [], []
        for m in df.market.unique():
            sel = ok & (df.market == m).values
            if sel.sum() == 0:
                continue
            for tau in TAUS:
                vf, vc = np.zeros(len(cal)), np.zeros(len(cal))
                np.add.at(vf, pos[sel], pinball(df.y.values[sel], df[f"FIXED_{tau}"].values[sel], tau))
                np.add.at(vc, pos[sel], pinball(df.y.values[sel], df[f"{c}_{tau}"].values[sel], tau))
                pts.append(1 - vf.sum() / vc.sum())
                with np.errstate(invalid="ignore", divide="ignore"):
                    bts.append(1 - (counts @ vf) / (counts @ vc))
        bt = np.nanmean(np.stack(bts), axis=0)
        out[f"G_vs_{c}"] = [float(np.mean(pts)), *np.nanquantile(bt, [.025, .975]).tolist()]
        out[f"n_scored_vs_{c}"] = int(ok.sum())
        for tau in TAUS:
            out[f"cov_{c}_{tau}"] = float((df.y[ok] <= df[f"{c}_{tau}"][ok]).mean())
    return out


def main():
    run = HERE / "results" / datetime.now(timezone.utc).strftime("holdout12_%Y%m%dT%H%M%SZ")
    run.mkdir(parents=True, exist_ok=False)
    series = load()
    rng = np.random.default_rng(SEED)
    res = []
    # H1: 2026, 10 series
    h1 = []
    for m in ["SPX", *TARGETS]:
        pool = [p for p in ["SPX", *TARGETS] if p != m]
        h1.append(forecasts(series, m, "2026-01-01", "2026-11-10", 12, pool))
    h1 = pd.concat(h1, ignore_index=True)
    h1.to_csv(run / "h1_2026.csv.gz", index=False)
    res.append(evaluate(h1, "H1_2026", rng, ["POOL", "LOCAL"]))
    # H2: SMH
    h2 = forecasts(series, "SMH", "2025-09-16", "2026-11-10", None, ["SPX", *TARGETS])
    h2.to_csv(run / "h2_smh.csv.gz", index=False)
    res.append(evaluate(h2, "H2_SMH", rng, ["POOL", "LOCAL"]))
    # H3: S&P 500 1990-2004
    s = spx_long()
    d = pd.to_datetime(pd.Series(s.index)).values.astype("datetime64[D]")
    series_long = {"SPXL": (d, s.values.astype(float))}
    h3 = forecasts(series_long, "SPXL", "1990-01-02", "2004-12-31", 60, None)
    h3.to_csv(run / "h3_spx_1990_2004.csv.gz", index=False)
    res.append(evaluate(h3, "H3_SPX_1990_2004", rng, ["LOCAL"]))
    fails = [r["holdout"] for r in res if r["kupiec_p_0.95"] < 0.05]
    verdict = "PASS" if not fails else "FAIL"
    out = dict(verdict=verdict, failing=fails, fixed=FIXED, holdouts=res)
    (run / "results.json").write_text(json.dumps(out, indent=1, default=float))
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()  # noqa: E731
    (run / "manifest.json").write_text(json.dumps(dict(
        command=" ".join([Path(sys.executable).name] + sys.argv), commit=git("rev-parse", "HEAD"),
        worktree_dirty=bool(git("status", "--porcelain")), utc=datetime.now(timezone.utc).isoformat(), seed=SEED,
        draws=DRAWS, block=BLOCK, python=sys.version, platform=platform.platform(), numpy=np.__version__,
        pandas=pd.__version__, prereg12_sha256=sha256(HERE / "PREREG12.md"), script_sha256=sha256(Path(__file__)),
        panel_sha256=sha256(HERE / "data_build/etf_panel.csv.gz")), indent=1))
    print(json.dumps(out, indent=1, default=float))
    print("RUN", run)


if __name__ == "__main__":
    main()
