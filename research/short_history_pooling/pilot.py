"""Short-history pooling pilot. Design and kill criterion: PREREG.md (fixed before the first run).

Usage: python research/short_history_pooling/pilot.py [--draws 1999] [--sanity-only]
Each run writes a new directory under research/short_history_pooling/results/; nothing is overwritten.
"""
import argparse
import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
INPUTS = ROOT / "paper/transfer/replication/revision"
TAUS = np.array([0.50, 0.90, 0.95])
LOCAL_MONTHS = [6, 12, 24, 36, 60]
BORROW_MONTHS = 60
N0 = 12            # SHRINK prior strength in nonoverlapping windows (PREREG, not tuned)
MIN_OBS = 20       # minimum matured observations for any empirical quantile
BLOCK = 126
SEED = 20261213
MATURITY = np.timedelta64(30, "D")
TEST = ("2017-01-01", "2025-12-31")
LATER = ("2026-01-01", "2026-12-31")


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load():
    o = pd.read_csv(INPUTS / "original_median_inputs.csv.gz", parse_dates=["origin"])
    series = {}
    for m, g in o.groupby("market"):
        g = g.sort_values("origin")
        series[m] = (g.origin.values.astype("datetime64[D]"), g.target_rv_iv.values)
    spx = o.drop_duplicates("origin").sort_values("origin")
    series["SPX"] = (spx.origin.values.astype("datetime64[D]"), spx.spx_rv_iv.values)
    c = pd.read_csv(INPUTS / "calibration_history.csv.gz", parse_dates=["date"]).sort_values("date")
    noopt = (c.date.values.astype("datetime64[D]"), c.ewz_z.values, (c.ewz_x / c.ewz_z).values)
    return series, noopt


def months_back(t, months):
    return (pd.Timestamp(t) - pd.DateOffset(months=months)).to_datetime64().astype("datetime64[D]")


def window(dates, values, t, months):
    """Matured observations s with t - months <= s and s + 30 < t."""
    lo = np.searchsorted(dates, months_back(t, months), side="left")
    hi = np.searchsorted(dates, t - MATURITY, side="left")
    x = values[lo:hi]
    x = x[np.isfinite(x)]
    first = dates[lo] if hi > lo else None
    return x, first


def quantiles(x):
    return np.quantile(x, TAUS) if len(x) >= MIN_OBS else np.full(len(TAUS), np.nan)


def pinball(y, q, tau):
    u = y - q
    return np.maximum(tau * u, (tau - 1) * u)


def forecasts(series, noopt, market):
    dates, y = series[market]
    pool_names = ["SPX"] + [m for m in series if m not in ("SPX", market)]
    keep = (dates >= np.datetime64(TEST[0])) & (dates <= np.datetime64(LATER[1]))
    rows = []
    for t, yt in zip(dates[keep], y[keep]):
        row = {"date": t, "y": yt}
        q_spx = quantiles(window(*series["SPX"], t, BORROW_MONTHS)[0])
        pooled = np.concatenate([window(*series[p], t, BORROW_MONTHS)[0] for p in pool_names])
        q_pool = quantiles(pooled)
        for j, tau in enumerate(TAUS):
            row[f"SPX_{tau}"] = q_spx[j]
            row[f"POOL_{tau}"] = q_pool[j]
        for L in LOCAL_MONTHS:
            x, first = window(dates, y, t, L)
            q_loc = quantiles(x)
            span = 0 if first is None else int(((t - MATURITY) - first) / np.timedelta64(1, "D"))
            n = max(span // 30, 0)
            w = n / (n + N0)
            q_shr = np.exp(w * np.log(q_loc) + (1 - w) * np.log(q_pool))
            for j, tau in enumerate(TAUS):
                row[f"LOCAL{L}_{tau}"] = q_loc[j]
                row[f"SHRINK{L}_{tau}"] = q_shr[j]
            if market == "EWZ":
                nd, z, b_over_q = noopt
                zt, _ = window(nd, z, t, L)
                i = np.searchsorted(nd, t)
                ratio_t = b_over_q[i] if i < len(nd) and nd[i] == t else np.nan
                q_no = quantiles(zt) * ratio_t
                for j, tau in enumerate(TAUS):
                    row[f"NOOPT{L}_{tau}"] = q_no[j]
        rows.append(row)
    return pd.DataFrame(rows)


def block_indices(n, draws, rng):
    nb = int(np.ceil(n / BLOCK))
    starts = rng.integers(0, n, size=(draws, nb))
    return ((starts[:, :, None] + np.arange(BLOCK)) % n).reshape(draws, -1)[:, :n]


def nonoverlapping(dates):
    keep, nxt = [], None
    for i, d in enumerate(dates):
        if nxt is None or d >= nxt:
            keep.append(i)
            nxt = d + MATURITY
    return np.array(keep)


def kupiec(hits, tau):
    n, k = len(hits), hits.sum()
    if k in (0, n):
        ll1 = 0.0
    else:
        p = k / n
        ll1 = k * np.log(p) + (n - k) * np.log(1 - p)
    ll0 = k * np.log(tau) + (n - k) * np.log(1 - tau)
    return chi2.sf(-2 * (ll0 - ll1), 1)


def christoffersen(hits):
    h = hits.astype(int)
    a, b = h[:-1], h[1:]
    n00, n01 = ((a == 0) & (b == 0)).sum(), ((a == 0) & (b == 1)).sum()
    n10, n11 = ((a == 1) & (b == 0)).sum(), ((a == 1) & (b == 1)).sum()
    def ll(n_stay, n_move):
        tot = n_stay + n_move
        if tot == 0 or n_move in (0, tot):
            return 0.0
        p = n_move / tot
        return n_move * np.log(p) + n_stay * np.log(1 - p)
    p = (n01 + n11) / max(len(a), 1)
    ll0 = 0.0 if p in (0, 1) else (n01 + n11) * np.log(p) + (n00 + n10) * np.log(1 - p)
    ll1 = ll(n00, n01) + ll(n11, n10)
    return chi2.sf(max(-2 * (ll0 - ll1), 0.0), 1)


def evaluate(df, market, period, draws, rng):
    methods = sorted({c.rsplit("_", 1)[0] for c in df.columns if "_" in c})
    cols = [f"{m}_{tau}" for m in methods for tau in TAUS]
    df = df.dropna(subset=cols).reset_index(drop=True)
    n = len(df)
    y = df.y.values
    idx = block_indices(n, draws, rng)
    nov = nonoverlapping(df.date.values)
    out = []
    for tau in TAUS:
        losses = {m: pinball(y, df[f"{m}_{tau}"].values, tau) for m in methods}
        hits = {m: (y <= df[f"{m}_{tau}"].values) for m in methods}
        for L in LOCAL_MONTHS:
            ref = losses[f"LOCAL{L}"]
            for m in methods:
                if m not in ("SPX", "POOL", f"LOCAL{L}", f"SHRINK{L}", f"NOOPT{L}"):
                    continue
                d = ref - losses[m]
                boot = d[idx].mean(axis=1)
                cov_boot = hits[m][idx].mean(axis=1)
                out.append(dict(
                    market=market, period=period, tau=tau, L=L, method=m.rstrip("0123456789") if m != "SPX" else m,
                    n=n, mean_loss=losses[m].mean(), D=d.mean(),
                    D_lo=np.quantile(boot, 0.025), D_hi=np.quantile(boot, 0.975),
                    rel_gain_pct=100 * d.mean() / ref.mean(),
                    coverage=hits[m].mean(), cov_lo=np.quantile(cov_boot, 0.025), cov_hi=np.quantile(cov_boot, 0.975),
                    n_nonoverlap=len(nov), kupiec_p=kupiec(hits[m][nov], tau), christoffersen_p=christoffersen(hits[m][nov]),
                ))
    return out, df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--draws", type=int, default=1999)
    ap.add_argument("--sanity-only", action="store_true")
    args = ap.parse_args()
    series, noopt = load()
    if args.sanity_only:
        f = forecasts(series, noopt, "EWZ")
        h = f[(f.date >= np.datetime64(TEST[0])) & (f.date <= np.datetime64(TEST[1]))].dropna(subset=["SPX_0.5", "LOCAL60_0.5"])
        print("EWZ sanity, tau=0.5, 2017-2025: n", len(h),
              "SPX coverage", round(100 * (h.y <= h["SPX_0.5"]).mean(), 2),
              "LOCAL60 coverage", round(100 * (h.y <= h["LOCAL60_0.5"]).mean(), 2),
              "(paper: 2,262 dates, 27.5 and 55.9 on matched dates with >=1,000 obs)")
        return
    run = HERE / "results" / datetime.now(timezone.utc).strftime("run_%Y%m%dT%H%M%SZ")
    run.mkdir(parents=True, exist_ok=False)
    rng = np.random.default_rng(SEED)
    cells = []
    for market in sorted(m for m in series if m != "SPX"):
        f = forecasts(series, noopt, market)
        f.to_csv(run / f"forecasts_{market}.csv.gz", index=False)
        for period, (a, b) in (("2017-2025", TEST), ("2026", LATER)):
            sub = f[(f.date >= np.datetime64(a)) & (f.date <= np.datetime64(b))]
            res, used = evaluate(sub, market, period, args.draws, rng)
            cells += res
            print(market, period, "dates used", len(used), "of", len(sub), flush=True)
    cells = pd.DataFrame(cells)
    cells.to_csv(run / "cells.csv", index=False)
    commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain"], capture_output=True, text=True).stdout
    manifest = dict(
        command=" ".join([Path(sys.executable).name] + sys.argv), commit=commit, worktree_dirty=bool(dirty.strip()),
        utc=datetime.now(timezone.utc).isoformat(), seed=SEED, draws=args.draws, block=BLOCK, n0=N0, min_obs=MIN_OBS,
        taus=TAUS.tolist(), local_months=LOCAL_MONTHS, borrow_months=BORROW_MONTHS,
        python=sys.version, platform=platform.platform(), processor=platform.processor(),
        numpy=np.__version__, pandas=pd.__version__, scipy=__import__("scipy").__version__,
        inputs={p.name: sha256(p) for p in (INPUTS / "original_median_inputs.csv.gz", INPUTS / "calibration_history.csv.gz")},
        prereg_sha256=sha256(HERE / "PREREG.md"), pilot_sha256=sha256(Path(__file__)),
    )
    (run / "manifest.json").write_text(json.dumps(manifest, indent=1))
    # Pre-registered decision.
    k = cells[(cells.period == "2017-2025") & (cells.L == 12) & (cells.method == "SHRINK") & (cells.tau > 0.5)]
    sig = k.assign(win=k.D_lo > 0).groupby("market").win.all()
    verdict = dict(markets_passing=sig[sig].index.tolist(), n_passing=int(sig.sum()), required=3,
                   survives=bool(sig.sum() >= 3))
    (run / "verdict.json").write_text(json.dumps(verdict, indent=1))
    print("RUN", run)
    print("VERDICT", verdict)


if __name__ == "__main__":
    main()
