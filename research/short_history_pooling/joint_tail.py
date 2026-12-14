"""Test 4 (PREREG4.md): joint dispersion test, pre-2017 holdout, shared-calendar block bootstrap.

Usage: python research/short_history_pooling/joint_tail.py   (after build_panel.py)
Writes a new directory results/joint_<UTC>/; nothing is overwritten.
"""
import csv
import io
import json
import platform
import subprocess
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "paper/transfer/replication"))
from market_tests import market_ratios  # noqa: E402
from pilot import sha256  # noqa: E402

PANEL = HERE / "data_build/etf_panel.csv.gz"
TARGETS = ["EWZ", "EEM", "EFA", "FXI", "GDX", "GLD", "USO", "SLV", "TLT"]
TAUS = np.array([0.50, 0.75, 0.90, 0.95, 0.975])
GRID = np.round(np.arange(0.50, 0.991, 0.01), 2)
BLOCK, DRAWS, SEED = 126, 1999, 20261219
SAMPLES = {"pre-2017 (holdout)": (None, "2016-12-31"), "full": (None, None), "2017-2025 (discovery)": ("2017-01-01", "2025-12-31")}
J = {t: i for i, t in enumerate(TAUS)}


def log_gaps(S, Y):
    """Delta(tau) per market for 1-D S and 2-D Y (dates x markets) with NaNs."""
    out = np.full((Y.shape[1], len(TAUS)), np.nan)
    for k in range(Y.shape[1]):
        ok = np.isfinite(Y[:, k]) & np.isfinite(S)
        if ok.sum() > 2 * BLOCK:
            out[k] = np.log(np.quantile(Y[ok, k], TAUS)) - np.log(np.quantile(S[ok], TAUS))
    return out


def boot_gaps(S, Y, idx):
    """Delta draws: (draws, markets, taus), same calendar resample for every market."""
    Sb = S[idx]
    out = np.full((idx.shape[0], Y.shape[1], len(TAUS)), np.nan)
    for k in range(Y.shape[1]):
        Yb = Y[:, k][idx]
        Sk = np.where(np.isfinite(Yb), Sb, np.nan)
        out[:, k, :] = (np.log(np.nanquantile(Yb, TAUS, axis=1)) - np.log(np.nanquantile(Sk, TAUS, axis=1))).T
    return out


def spx_long():
    """S&P 500 R/Q since 1990 from the raw cached Cboe files (no 2005 cut)."""
    def parse(name):
        rows = csv.DictReader(io.StringIO((HERE / "data_cache" / name).read_text(encoding="utf-8-sig")))
        out = {}
        for r in rows:
            v = list(r.values())
            if v[-1] not in ("", ".", None) and float(v[-1]) > 0:
                out[datetime.strptime(v[0], "%m/%d/%Y").date()] = float(v[-1])
        return out
    spx, vix = parse("SPX.csv"), parse("VIX.csv")
    days = sorted(d for d in spx if d.weekday() < 5 and date(1990, 1, 2) <= d <= date(2026, 12, 10))
    r = market_ratios(days, [spx.get(d) for d in days], [vix.get(d) for d in days])
    return pd.Series(r).sort_index()


def main():
    p = pd.read_csv(PANEL, parse_dates=["origin"])
    wide = p.pivot(index="origin", columns="market", values="rv_iv").sort_index()
    run = HERE / "results" / datetime.now(timezone.utc).strftime("joint_%Y%m%dT%H%M%SZ")
    run.mkdir(parents=True, exist_ok=False)
    rng = np.random.default_rng(SEED)
    summary, per_market = {}, []
    for name, (a, b) in SAMPLES.items():
        w = wide.loc[a:b, ["SPX", *TARGETS]]
        w = w[w.SPX.notna()]
        S, Y = w.SPX.values, w[TARGETS].values
        n = len(S)
        nb = int(np.ceil(n / BLOCK))
        starts = rng.integers(0, n, size=(DRAWS, nb))
        idx = ((starts[:, :, None] + np.arange(BLOCK)) % n).reshape(DRAWS, -1)[:, :n]
        point, draws = log_gaps(S, Y), boot_gaps(S, Y, idx)
        gamma = lambda d, hi: d[..., J[0.5]] - d[..., J[hi]]  # noqa: E731
        res = {"n_calendar": n, "first": str(w.index.min().date()), "last": str(w.index.max().date())}
        for hi in (0.90, 0.95, 0.975):
            g_pt, g_bt = gamma(point, hi), gamma(draws, hi)
            gb = np.nanmean(g_bt, axis=1)
            res[f"gamma_bar_{hi}"] = dict(estimate=float(np.nanmean(g_pt)), lo95=float(np.quantile(gb, .025)),
                                          hi95=float(np.quantile(gb, .975)), share_draws_positive=float((gb > 0).mean()))
        for t in TAUS:
            db = np.nanmean(draws[..., J[t]], axis=1)
            res[f"delta_bar_{t}"] = dict(estimate=float(np.nanmean(point[:, J[t]])), lo95=float(np.quantile(db, .025)), hi95=float(np.quantile(db, .975)))
        for k, m in enumerate(TARGETS):
            ok = np.isfinite(Y[:, k])
            dense = np.log(np.quantile(Y[ok, k], GRID)) - np.log(np.quantile(S[ok], GRID))
            neg = np.where(dense < 0)[0]
            g = gamma(draws[:, k, :], 0.95)
            per_market.append(dict(sample=name, market=m, n=int(ok.sum()),
                                   **{f"delta_{t}": point[k, J[t]] for t in TAUS},
                                   gamma_95=point[k, J[0.5]] - point[k, J[0.95]],
                                   gamma_95_lo=np.quantile(g, .025), gamma_95_hi=np.quantile(g, .975),
                                   crossing_tau=float(GRID[neg[0]]) if len(neg) else None))
        summary[name] = res
        print(name, json.dumps(res["gamma_bar_0.95"]), flush=True)
    pd.DataFrame(per_market).to_csv(run / "per_market.csv", index=False)
    pre = summary["pre-2017 (holdout)"]["gamma_bar_0.95"]
    verdict = "SUPPORTED" if pre["lo95"] > 0 else ("CONTRADICTED" if pre["hi95"] < 0 else "INCONCLUSIVE")
    summary["verdict"] = dict(primary="Gamma_bar at 0.95, pre-2017 holdout", **pre, verdict=verdict)
    # Descriptive: S&P 500 own dispersion since 1990.
    s = spx_long()
    periods = {"1990-1999": ("1990", "1999"), "2000-2007": ("2000", "2007"), "2008-2016": ("2008", "2016"), "2017-2025": ("2017", "2025")}
    rows = []
    for lbl, (a, b) in periods.items():
        x = s[(s.index >= date(int(a), 1, 1)) & (s.index <= date(int(b), 12, 31))].values
        q = np.quantile(x, TAUS)
        rows.append(dict(period=lbl, n=len(x), **{f"q_{t}": v for t, v in zip(TAUS, q)}, log_q95_over_q50=np.log(q[J[0.95]] / q[J[0.5]])))
    pd.DataFrame(rows).to_csv(run / "spx_dispersion_since_1990.csv", index=False)
    (run / "summary.json").write_text(json.dumps(summary, indent=1))
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()  # noqa: E731
    (run / "manifest.json").write_text(json.dumps(dict(
        command=" ".join([Path(sys.executable).name] + sys.argv), commit=git("rev-parse", "HEAD"),
        worktree_dirty=bool(git("status", "--porcelain")), utc=datetime.now(timezone.utc).isoformat(),
        seed=SEED, draws=DRAWS, block=BLOCK, taus=TAUS.tolist(), targets=TARGETS, python=sys.version,
        platform=platform.platform(), numpy=np.__version__, pandas=pd.__version__, panel_sha256=sha256(PANEL),
        spx_csv_sha256=sha256(HERE / "data_cache/SPX.csv"), vix_csv_sha256=sha256(HERE / "data_cache/VIX.csv"),
        prereg4_sha256=sha256(HERE / "PREREG4.md"), script_sha256=sha256(Path(__file__))), indent=1))
    print("RUN", run)
    print("VERDICT", json.dumps(summary["verdict"]))


if __name__ == "__main__":
    main()
