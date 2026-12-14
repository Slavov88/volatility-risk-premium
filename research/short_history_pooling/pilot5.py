"""Pilot 5 (PREREG5.md): quantile-regression baselines (QRIV, HAR, HARIV), local and pooled, against SHRINK.

Usage: python research/short_history_pooling/pilot5.py   (after build_panel.py and build_features.py)
Writes a new directory results/pilot5_<UTC>/; nothing is overwritten.
"""
import json
import platform
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.optimize import linprog

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
FEATURES = HERE / "data_build/features.csv.gz"
TARGETS = ["EWZ", "EEM", "EFA", "FXI", "GDX", "GLD", "USO", "SLV", "TLT"]
TAUS = (0.50, 0.90, 0.95)
MODELS = {"QRIV": ["logQ"], "HAR": ["logRVw", "logRVm"], "HARIV": ["logQ", "logRVw", "logRVm"]}
MIN_ROWS, THIN, POOL_MONTHS = 60, 5, 60
BLOCK, DRAWS, SEED = 126, 1999, 20261220
DAY30 = np.timedelta64(30, "D")
PAIRS = [  # (method A, method B): D = loss(B) - loss(A); positive means A is better
    ("SHRINK12", "QRIVloc12", "Q1"), ("SHRINK12", "HARIVloc12", "Q1"), ("HARIVpool12", "HARIVloc12", "Q2"),
    ("QRIVpool12", "QRIVloc12", "sec"), ("HARpool12", "HARloc12", "sec"), ("SHRINK12", "HARIVpool12", "sec"),
    ("POOL", "HARIVpool12", "sec"), ("QRIVloc12", "LOCAL12", "sec"), ("HARIVloc12", "LOCAL12", "sec"),
    ("HARIVloc12", "HARloc12", "sec"), ("QRIVloc60", "LOCAL60", "sec"), ("HARIVloc60", "LOCAL60", "sec"),
    ("HARIVloc60", "HARloc60", "sec"), ("HARIVloc60", "QRIVloc60", "sec"),
]


def qr_fit(X, y, tau):
    n, p = X.shape
    c = np.r_[np.zeros(p), tau * np.ones(n), (1 - tau) * np.ones(n)]
    A = sparse.hstack([sparse.csr_matrix(X), sparse.eye(n), -sparse.eye(n)]).tocsc()
    r = linprog(c, A_eq=A, b_eq=y, bounds=[(None, None)] * p + [(0, None)] * (2 * n), method="highs")
    return r.x[:p] if r.status == 0 else None


def months_back(t, months):
    return (pd.Timestamp(t) - pd.DateOffset(months=months)).to_datetime64().astype("datetime64[D]")


def load_features():
    f = pd.read_csv(FEATURES, parse_dates=["origin"]).sort_values("origin")
    f["logR"] = np.log(f.y) + f.logQ
    return {m: g.reset_index(drop=True) for m, g in f.groupby("market")}


def rows_between(g, start, fit_date):
    d = g.origin.values.astype("datetime64[D]")
    return g[(d >= start) & (d + DAY30 < fit_date)]


def regression_forecasts(target):
    data = load_features()
    g = data[target]
    test = g[g.origin >= "2017-01-01"].copy()
    test["month"] = test.origin.dt.to_period("M")
    pool_names = ["SPX"] + [m for m in TARGETS if m != target]
    out = []
    for _, month in test.groupby("month"):
        fit = month.origin.values[0].astype("datetime64[D]")
        train = {f"loc{L}": rows_between(g, months_back(fit, L), fit) for L in (12, 60)}
        pool = [rows_between(data[p], months_back(fit, POOL_MONTHS), fit).iloc[::THIN] for p in pool_names]
        train["pool12"] = pd.concat(pool + [train["loc12"].iloc[::THIN]])
        res = month[["origin", "y"]].copy()
        for model, cols in MODELS.items():
            Xt = np.c_[np.ones(len(month)), month[cols].values]
            for key, tr in train.items():
                for tau in TAUS:
                    name = f"{model}{key}_{tau}"
                    b = qr_fit(np.c_[np.ones(len(tr)), tr[cols].values], tr.logR.values, tau) if len(tr) >= MIN_ROWS else None
                    res[name] = np.exp(Xt @ b - month.logQ.values) if b is not None else np.nan
        out.append(res)
    return target, pd.concat(out).rename(columns={"origin": "date"})


def ratio_forecasts(target):
    import pilot2
    series = pilot2.load()
    f = pilot2.forecasts(series, target)
    keep = ["date", "y"] + [f"{m}_{t}" for m in ("LOCAL12", "LOCAL60", "SHRINK12", "POOL") for t in TAUS]
    return f[keep]


def pinball(y, q, tau):
    u = y - q
    return np.maximum(tau * u, (tau - 1) * u)


def evaluate(df, market, period, rng):
    methods = sorted({c.rsplit("_", 1)[0] for c in df.columns if "_" in c})
    df = df.dropna(subset=[f"{m}_{t}" for m in methods for t in TAUS]).reset_index(drop=True)
    n, y = len(df), df.y.values
    nb = int(np.ceil(n / BLOCK))
    idx = ((rng.integers(0, n, size=(DRAWS, nb))[:, :, None] + np.arange(BLOCK)) % n).reshape(DRAWS, -1)[:, :n]
    pairs, mrows = [], []
    for tau in TAUS:
        loss = {m: pinball(y, df[f"{m}_{tau}"].values, tau) for m in methods}
        for m in methods:
            mrows.append(dict(market=market, period=period, tau=tau, method=m, n=n, mean_loss=loss[m].mean(),
                              coverage=(y <= df[f"{m}_{tau}"].values).mean()))
        for a, b, role in PAIRS:
            d = loss[b] - loss[a]
            boot = d[idx].mean(axis=1)
            pairs.append(dict(market=market, period=period, tau=tau, A=a, B=b, role=role, n=n, D=d.mean(),
                              lo95=np.quantile(boot, .025), hi95=np.quantile(boot, .975),
                              gain_pct=100 * d.mean() / loss[b].mean(), share_days_A_better=(d > 0).mean()))
    return pairs, mrows, n


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=3)
    args = ap.parse_args()
    run = HERE / "results" / datetime.now(timezone.utc).strftime("pilot5_%Y%m%dT%H%M%SZ")
    run.mkdir(parents=True, exist_ok=False)
    if args.workers == 1:  # in-process, no extra interpreters (low-memory machines)
        reg, rat = {}, {}
        for m in TARGETS:
            reg[m] = regression_forecasts(m)[1]
            rat[m] = ratio_forecasts(m)
            print("forecasts done", m, flush=True)
    else:
        with ProcessPoolExecutor(max_workers=args.workers) as ex:
            reg = dict(ex.map(regression_forecasts, TARGETS))
            rat = dict(zip(TARGETS, ex.map(ratio_forecasts, TARGETS)))
    rng = np.random.default_rng(SEED)
    pairs, mrows, used = [], [], {}
    for m in TARGETS:
        r = rat[m].copy()
        r["date"] = pd.to_datetime(r.date)
        f = r.merge(reg[m].drop(columns="y"), on="date", how="inner")
        f.to_csv(run / f"forecasts_{m}.csv.gz", index=False)
        for period, (a, b) in (("2017-2025", ("2017-01-01", "2025-12-31")), ("2026", ("2026-01-01", "2026-12-31"))):
            sub = f[(f.date >= a) & (f.date <= b)]
            p, mr, n = evaluate(sub, m, period, rng)
            pairs += p
            mrows += mr
            used[f"{m} {period}"] = [n, len(sub)]
            print(m, period, "common dates", n, "of", len(sub), flush=True)
    P, M = pd.DataFrame(pairs), pd.DataFrame(mrows)
    P.to_csv(run / "pairs.csv", index=False)
    M.to_csv(run / "methods.csv", index=False)
    h = P[(P.period == "2017-2025") & (P.tau > 0.5)]

    def count(a, b):
        x = h[(h.A == a) & (h.B == b)].assign(w=lambda t: t.lo95 > 0).groupby("market").w.all()
        return set(x[x].index)
    q1 = count("SHRINK12", "QRIVloc12") & count("SHRINK12", "HARIVloc12")
    q2 = count("HARIVpool12", "HARIVloc12")
    verdict = dict(Q1=dict(markets=sorted(q1), n=len(q1), required=5, survives=len(q1) >= 5),
                   Q2=dict(markets=sorted(q2), n=len(q2), required=5, survives=len(q2) >= 5))
    (run / "verdict.json").write_text(json.dumps(verdict, indent=1))
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()  # noqa: E731
    sha = lambda p: __import__("hashlib").sha256(p.read_bytes()).hexdigest()  # noqa: E731
    (run / "manifest.json").write_text(json.dumps(dict(
        command=" ".join([Path(sys.executable).name] + sys.argv), commit=git("rev-parse", "HEAD"),
        worktree_dirty=bool(git("status", "--porcelain")), utc=datetime.now(timezone.utc).isoformat(), seed=SEED,
        draws=DRAWS, block=BLOCK, thin=THIN, min_rows=MIN_ROWS, models=MODELS, taus=TAUS, dates_used=used,
        python=sys.version, platform=platform.platform(), processor=platform.processor(), numpy=np.__version__,
        pandas=pd.__version__, scipy=__import__("scipy").__version__, features_sha256=sha(FEATURES),
        panel_sha256=sha(HERE / "data_build/etf_panel.csv.gz"), prereg5_sha256=sha(HERE / "PREREG5.md"),
        script_sha256=sha(Path(__file__))), indent=1))
    print("RUN", run)
    print("VERDICT", json.dumps(verdict))


if __name__ == "__main__":
    main()
