"""Test 6 (PREREG6.md): choose the shrinkage weight n0 on pre-2017 origins, evaluate 2017-2025 once.

Usage: python research/short_history_pooling/tune_n0.py   (after build_panel.py)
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
from pilot import BLOCK, BORROW_MONTHS, MATURITY, MIN_OBS, TAUS, TEST, block_indices, pinball, quantiles, sha256, window  # noqa: E402
from pilot2 import TARGETS, load  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PANEL = HERE / "data_build/etf_panel.csv.gz"
SEED = 20261221
DRAWS = 1999
TUNE_END = np.datetime64("2016-11-30")
TUNE_L = [6, 12, 24, 36]
ALL_L = [6, 12, 24, 36, 60]
GRID = [0, 1, 2, 3, 6, 12, 24, 48, 96, 192, np.inf]
MIN_TUNE = 252
TAIL = [1, 2]  # indices of 0.90 and 0.95 in TAUS
MED = 0


def base_forecasts(series, market):
    """Raw ingredients per origin: y, pooled quantiles, local quantiles and months of history for each L."""
    dates, y = series[market]
    pool_names = ["SPX"] + [m for m in TARGETS if m != market]
    keep = dates <= np.datetime64(TEST[1])
    d, yy = dates[keep], y[keep]
    qp = np.full((len(d), len(TAUS)), np.nan)
    ql = {L: np.full((len(d), len(TAUS)), np.nan) for L in ALL_L}
    nm = {L: np.zeros(len(d)) for L in ALL_L}
    for i, t in enumerate(d):
        qp[i] = quantiles(np.concatenate([window(*series[p], t, BORROW_MONTHS)[0] for p in pool_names]))
        for L in ALL_L:
            x, first = window(dates, y, t, L)
            ql[L][i] = quantiles(x)
            span = 0 if first is None else int(((t - MATURITY) - first) / np.timedelta64(1, "D"))
            nm[L][i] = max(span // 30, 0)
    return dict(date=d, y=yy, qp=qp, ql=ql, nm=nm)


def shrink(b, L, n0):
    ql, qp, n = b["ql"][L], b["qp"], b["nm"][L][:, None]
    if n0 == 0:
        return ql.copy()
    if np.isinf(n0):
        return qp.copy()
    w = n / (n + n0)
    return np.exp(w * np.log(ql) + (1 - w) * np.log(qp))


def loss(b, q, j):
    return pinball(b["y"], q[:, j], TAUS[j])


def objective(base, mask_fn, n0, js, targets, Ls):
    """Mean over (target, L, tau in js) of mean loss(SHRINK(L, n0)) / mean loss(POOL)."""
    vals = []
    for m in targets:
        b = base[m]
        for L in Ls:
            ok = mask_fn(b) & np.isfinite(b["ql"][L]).all(1) & np.isfinite(b["qp"]).all(1)
            if ok.sum() < MIN_TUNE:
                continue
            q = shrink(b, L, n0)
            for j in js:
                vals.append(loss(b, q, j)[ok].mean() / loss(b, b["qp"], j)[ok].mean())
    return float(np.mean(vals)), len(vals)


def choose(curve):
    best = min(curve.values())
    return max(k for k, v in curve.items() if v == best)  # ties go to the larger n0


def main():
    series = load()
    run = HERE / "results" / datetime.now(timezone.utc).strftime("tune6_%Y%m%dT%H%M%SZ")
    run.mkdir(parents=True, exist_ok=False)
    base = {}
    for m in TARGETS:
        base[m] = base_forecasts(series, m)
        print("built", m, len(base[m]["date"]), flush=True)

    tune_mask = lambda b: b["date"] <= TUNE_END  # noqa: E731
    test_mask = lambda b: (b["date"] >= np.datetime64(TEST[0])) & (b["date"] <= np.datetime64(TEST[1]))  # noqa: E731
    gname = lambda g: "inf" if np.isinf(g) else str(int(g))  # noqa: E731

    # ---- tuning ----
    rows = []
    for g in GRID:
        med, k_med = objective(base, tune_mask, g, [MED], TARGETS, TUNE_L)
        tail, k_tail = objective(base, tune_mask, g, TAIL, TARGETS, TUNE_L)
        rows.append(dict(n0=gname(g), median_obj=med, tail_obj=tail, cells_med=k_med, cells_tail=k_tail))
    tune = pd.DataFrame(rows)
    tune.to_csv(run / "tuning_curve.csv", index=False)
    n0_med = choose({g: objective(base, tune_mask, g, [MED], TARGETS, TUNE_L)[0] for g in GRID})
    n0_tail = choose({g: objective(base, tune_mask, g, TAIL, TARGETS, TUNE_L)[0] for g in GRID})
    loo = {}
    for m in TARGETS:
        rest = [t for t in TARGETS if t != m]
        loo[m] = dict(n0_med=gname(choose({g: objective(base, tune_mask, g, [MED], rest, TUNE_L)[0] for g in GRID})),
                      n0_tail=gname(choose({g: objective(base, tune_mask, g, TAIL, rest, TUNE_L)[0] for g in GRID})))
    tune_counts = {m: {L: int((tune_mask(base[m]) & np.isfinite(base[m]["ql"][L]).all(1)
                                & np.isfinite(base[m]["qp"]).all(1)).sum()) for L in TUNE_L} for m in TARGETS}
    print("TUNED n0_med", gname(n0_med), "n0_tail", gname(n0_tail), flush=True)
    print(tune.to_string(index=False), flush=True)

    # ---- holdout: losses on the shared calendar ----
    def methods_for(L):
        return {"TUNED": (lambda b: np.column_stack([shrink(b, L, n0_med)[:, 0], shrink(b, L, n0_tail)[:, 1:]])),
                "POOL": (lambda b: b["qp"]), "LOCAL": (lambda b: b["ql"][L]),
                "SHRINK12": (lambda b: shrink(b, L, 12)), "LOCAL60": (lambda b: b["ql"][60])}

    cal = np.unique(np.concatenate([base[m]["date"][test_mask(base[m])] for m in TARGETS]))
    N = len(cal)
    rng = np.random.default_rng(SEED)
    idx = block_indices(N, DRAWS, rng)
    counts = np.stack([np.bincount(r, minlength=N) for r in idx])  # draws x N multiplicities

    cells, per_target, coverage = [], [], []
    for L in [6, 12, 24, 36]:
        meths = methods_for(L)
        S, S_boot = {}, {}  # (market, method, j) -> total loss, bootstrap totals
        for m in TARGETS:
            b = base[m]
            qs = {k: f(b) for k, f in meths.items()}
            ok = test_mask(b)
            for q in qs.values():
                ok &= np.isfinite(q).all(1)
            pos = np.searchsorted(cal, b["date"][ok])
            for k, q in qs.items():
                for j in range(len(TAUS)):
                    v = np.zeros(N)
                    v[pos] = loss(b, q, j)[ok]
                    S[m, k, j] = v.sum()
                    S_boot[m, k, j] = counts @ v
                    if L == 12:
                        coverage.append(dict(market=m, method=k, tau=TAUS[j], n=int(ok.sum()),
                                             coverage=float((b["y"][ok] <= q[ok, j]).mean())))
        for comp in ["POOL", "LOCAL", "SHRINK12", "LOCAL60"]:
            for js, label in ((TAIL, "tail"), ([1], "0.90"), ([2], "0.95"), ([MED], "0.50")):
                pt = np.mean([1 - S[m, "TUNED", j] / S[m, comp, j] for m in TARGETS for j in js])
                bt = np.mean([1 - S_boot[m, "TUNED", j] / S_boot[m, comp, j] for m in TARGETS for j in js], axis=0)
                cells.append(dict(L=L, comparator=comp, taus=label, G=pt, lo=np.quantile(bt, .025), hi=np.quantile(bt, .975)))
                if label in ("0.90", "0.95", "0.50"):
                    j = js[0]
                    for m in TARGETS:
                        r = 1 - S_boot[m, "TUNED", j] / S_boot[m, comp, j]
                        per_target.append(dict(L=L, comparator=comp, tau=TAUS[j], market=m,
                                               G=1 - S[m, "TUNED", j] / S[m, comp, j],
                                               lo=np.quantile(r, .025), hi=np.quantile(r, .975)))
    cells, per_target = pd.DataFrame(cells), pd.DataFrame(per_target)
    cells.to_csv(run / "joint_cells.csv", index=False)
    per_target.to_csv(run / "per_target.csv", index=False)
    pd.DataFrame(coverage).to_csv(run / "coverage_L12.csv", index=False)

    # ---- oracle (not a forecast) ----
    oracle = []
    for g in GRID:
        oracle.append(dict(n0=gname(g), median_obj=objective(base, test_mask, g, [MED], TARGETS, [12])[0],
                           tail_obj=objective(base, test_mask, g, TAIL, TARGETS, [12])[0]))
    pd.DataFrame(oracle).to_csv(run / "oracle_curve_L12_2017_2025.csv", index=False)

    # ---- verdict ----
    prim = cells[(cells.L == 12) & (cells.taus == "tail")].set_index("comparator")
    gp, gl = prim.loc["POOL"], prim.loc["LOCAL"]
    if np.isinf(n0_tail) or n0_tail == 0:
        verdict = "ENDPOINT SELECTED"
    elif gp.lo > 0 and gl.lo > 0:
        verdict = "SUPPORTED"
    elif gl.hi < 0:
        verdict = "CONTRADICTED"
    elif gl.lo > 0 and gp.lo <= 0:
        verdict = "POOL SUFFICES"
    else:
        verdict = "INCONCLUSIVE"
    out = dict(verdict=verdict, n0_med=gname(n0_med), n0_tail=gname(n0_tail),
               G_POOL=[gp.G, gp.lo, gp.hi], G_LOCAL12=[gl.G, gl.lo, gl.hi], leave_one_out=loo)
    (run / "verdict.json").write_text(json.dumps(out, indent=1))

    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()  # noqa: E731
    manifest = dict(
        command=" ".join([Path(sys.executable).name] + sys.argv), commit=git("rev-parse", "HEAD"),
        worktree_dirty=bool(git("status", "--porcelain")), utc=datetime.now(timezone.utc).isoformat(),
        seed=SEED, draws=DRAWS, block=BLOCK, min_obs=MIN_OBS, taus=TAUS.tolist(), grid=[gname(g) for g in GRID],
        tune_end=str(TUNE_END), tune_L=TUNE_L, min_tune=MIN_TUNE, borrow_months=BORROW_MONTHS, targets=TARGETS,
        tune_counts=tune_counts, calendar_days=int(N),
        python=sys.version, platform=platform.platform(), processor=platform.processor(),
        numpy=np.__version__, pandas=pd.__version__,
        panel_sha256=sha256(PANEL), prereg6_sha256=sha256(HERE / "PREREG6.md"), script_sha256=sha256(Path(__file__)),
        pilot_sha256=sha256(HERE / "pilot.py"), pilot2_sha256=sha256(HERE / "pilot2.py"))
    (run / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(cells[cells.L == 12].to_string(index=False))
    print("RUN", run)
    print("VERDICT", json.dumps(out))


if __name__ == "__main__":
    main()
