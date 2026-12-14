"""Pilot 2 (PREREG2.md): ETF targets without U.S. equity duplicates, plus the SHAPE(L) method.

Reuses pilot 1's windowing, losses, bootstrap and tests unchanged.
Usage: python research/short_history_pooling/pilot2.py   (after build_panel.py)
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pilot import (BLOCK, BORROW_MONTHS, LATER, LOCAL_MONTHS, MATURITY, MIN_OBS, N0, SEED, TAUS, TEST,  # noqa: E402
                   block_indices, christoffersen, kupiec, nonoverlapping, pinball, quantiles, sha256, window)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PANEL = HERE / "data_build/etf_panel.csv.gz"
TARGETS = ["EWZ", "EEM", "EFA", "FXI", "GDX", "GLD", "USO", "SLV", "TLT"]
DRAWS = 1999
MED = int(np.where(TAUS == 0.5)[0][0])


def load():
    p = pd.read_csv(PANEL, parse_dates=["origin"])
    return {m: (g.origin.values.astype("datetime64[D]"), g.rv_iv.values)
            for m, g in p.sort_values("origin").groupby("market")}


def forecasts(series, market):
    dates, y = series[market]
    pool_names = ["SPX"] + [m for m in TARGETS if m != market]
    keep = (dates >= np.datetime64(TEST[0])) & (dates <= np.datetime64(LATER[1]))
    rows = []
    for t, yt in zip(dates[keep], y[keep]):
        row = {"date": t, "y": yt}
        q_spx = quantiles(window(*series["SPX"], t, BORROW_MONTHS)[0])
        q_pool = quantiles(np.concatenate([window(*series[p], t, BORROW_MONTHS)[0] for p in pool_names]))
        for j, tau in enumerate(TAUS):
            row[f"SPX_{tau}"], row[f"POOL_{tau}"] = q_spx[j], q_pool[j]
        for L in LOCAL_MONTHS:
            x, first = window(dates, y, t, L)
            q_loc = quantiles(x)
            span = 0 if first is None else int(((t - MATURITY) - first) / np.timedelta64(1, "D"))
            n = max(span // 30, 0)
            w = n / (n + N0)
            q_shr = np.exp(w * np.log(q_loc) + (1 - w) * np.log(q_pool))
            q_shape = q_loc[MED] * q_pool / q_pool[MED]
            for j, tau in enumerate(TAUS):
                row[f"LOCAL{L}_{tau}"], row[f"SHRINK{L}_{tau}"], row[f"SHAPE{L}_{tau}"] = q_loc[j], q_shr[j], q_shape[j]
        rows.append(row)
    return pd.DataFrame(rows)


def evaluate(df, market, period, rng):
    methods = sorted({c.rsplit("_", 1)[0] for c in df.columns if "_" in c})
    df = df.dropna(subset=[f"{m}_{tau}" for m in methods for tau in TAUS]).reset_index(drop=True)
    n, y = len(df), df.y.values
    if n < 2 * BLOCK:
        return [], df
    idx = block_indices(n, DRAWS, rng)
    nov = nonoverlapping(df.date.values)
    out = []
    for tau in TAUS:
        losses = {m: pinball(y, df[f"{m}_{tau}"].values, tau) for m in methods}
        hits = {m: (y <= df[f"{m}_{tau}"].values) for m in methods}
        for L in LOCAL_MONTHS:
            ref = losses[f"LOCAL{L}"]
            for m in ("SPX", "POOL", f"LOCAL{L}", f"SHRINK{L}", f"SHAPE{L}"):
                d = ref - losses[m]
                boot = d[idx].mean(axis=1)
                cov = hits[m][idx].mean(axis=1)
                out.append(dict(
                    market=market, period=period, tau=tau, L=L, method=m.rstrip("0123456789"), n=n,
                    mean_loss=losses[m].mean(), D=d.mean(), D_lo=np.quantile(boot, .025), D_hi=np.quantile(boot, .975),
                    rel_gain_pct=100 * d.mean() / ref.mean(), share_days_better=(d > 0).mean(),
                    coverage=hits[m].mean(), cov_lo=np.quantile(cov, .025), cov_hi=np.quantile(cov, .975),
                    n_nonoverlap=len(nov), kupiec_p=kupiec(hits[m][nov], tau), christoffersen_p=christoffersen(hits[m][nov])))
    return out, df


def main():
    series = load()
    run = HERE / "results" / datetime.now(timezone.utc).strftime("pilot2_%Y%m%dT%H%M%SZ")
    run.mkdir(parents=True, exist_ok=False)
    rng = np.random.default_rng(SEED)
    cells, used = [], {}
    for market in TARGETS:
        f = forecasts(series, market)
        f.to_csv(run / f"forecasts_{market}.csv.gz", index=False)
        for period, (a, b) in (("2017-2025", TEST), ("2026", LATER)):
            sub = f[(f.date >= np.datetime64(a)) & (f.date <= np.datetime64(b))]
            res, df = evaluate(sub, market, period, rng)
            cells += res
            used[f"{market} {period}"] = [len(df), len(sub), str(df.date.min())[:10] if len(df) else None, str(df.date.max())[:10] if len(df) else None]
            print(market, period, "dates used", len(df), "of", len(sub), flush=True)
    cells = pd.DataFrame(cells)
    cells.to_csv(run / "cells.csv", index=False)
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()  # noqa: E731
    manifest = dict(
        command=" ".join([Path(sys.executable).name] + sys.argv), commit=git("rev-parse", "HEAD"),
        worktree_dirty=bool(git("status", "--porcelain")), utc=datetime.now(timezone.utc).isoformat(),
        seed=SEED, draws=DRAWS, block=BLOCK, n0=N0, min_obs=MIN_OBS, taus=TAUS.tolist(), local_months=LOCAL_MONTHS,
        borrow_months=BORROW_MONTHS, targets=TARGETS, dates_used=used,
        python=sys.version, platform=platform.platform(), processor=platform.processor(),
        numpy=np.__version__, pandas=pd.__version__, scipy=__import__("scipy").__version__,
        panel_sha256=sha256(PANEL), panel_manifest=json.loads((HERE / "data_build/panel_manifest.json").read_text()),
        prereg2_sha256=sha256(HERE / "PREREG2.md"), pilot2_sha256=sha256(Path(__file__)), pilot_sha256=sha256(HERE / "pilot.py"))
    (run / "manifest.json").write_text(json.dumps(manifest, indent=1))
    k = cells[(cells.period == "2017-2025") & (cells.L == 12) & (cells.method == "SHRINK") & (cells.tau > 0.5)]
    win = k.assign(win=k.D_lo > 0).groupby("market").win.all()
    verdict = dict(markets_passing=win[win].index.tolist(), n_passing=int(win.sum()), n_targets=len(win),
                   required=5, survives=bool(win.sum() >= 5))
    (run / "verdict.json").write_text(json.dumps(verdict, indent=1))
    print("RUN", run)
    print("VERDICT", verdict)


if __name__ == "__main__":
    main()
