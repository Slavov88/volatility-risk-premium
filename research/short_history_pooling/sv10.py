"""Test 10 (PREREG10.md): rough log-volatility plus self-exciting (Hawkes) jumps in log variance.

Usage: python research/short_history_pooling/sv10.py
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
from pilot import sha256  # noqa: E402
from sv9 import BURN, D, H21, TARGET, moments, stats_from_paths, tail_stats  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SEED = 20261225
EMP = dict(q95=[1.8281352062264582, 1.6083283274422966, 2.1882817565787036],
           spread=[0.4022264096308761, 0.024428743855303164, 1.1770854530648582])  # test 9, results.json
DELTA = D * np.log(2) / 10
GAMMA = D * np.log(2) / 20
CONFIGS = {"C0_poisson": dict(n=0.0, lam0=4.0, muJ=0.5), "C1_hawkes05": dict(n=0.5, lam0=2.0, muJ=0.5),
           "C2_hawkes08": dict(n=0.8, lam0=0.8, muJ=0.5), "C3_hawkes08_big": dict(n=0.8, lam0=0.5, muJ=0.8)}
GRID = [(b, s) for b in (0.5, 1, 2, 4) for s in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0)]
H = 0.1
KLEN = 2000


def jumps(cfg, paths, n, rng):
    a = cfg["n"] * GAMMA
    dJ, dL = np.exp(-DELTA / D), np.exp(-GAMMA / D)
    J = np.zeros((paths, n)); L = np.zeros((paths, n))
    j = np.zeros(paths); lam = np.full(paths, cfg["lam0"] / max(1 - cfg["n"], 1e-9))
    for t in range(n):
        N = rng.poisson(lam / D)
        size = np.zeros(paths)
        idx = np.nonzero(N)[0]
        if len(idx):
            size[idx] = rng.gamma(N[idx], cfg["muJ"])
        j = j * dJ + size
        lam = cfg["lam0"] + (lam - cfg["lam0"]) * dL + a * N
        J[:, t], L[:, t] = j, lam
    return J, L


def g_table(cfg, lam_max, rng, inner=20000):
    """g_h(lambda) = E[exp(jump contributions arriving after t, at t+h) | lambda_t = lambda], h = 1..21."""
    grid = np.unique(np.concatenate([[cfg["lam0"]], np.geomspace(max(cfg["lam0"], 1e-3), lam_max * 1.05, 40)]))
    a = cfg["n"] * GAMMA
    dJ, dL = np.exp(-DELTA / D), np.exp(-GAMMA / D)
    G = np.empty((len(grid), H21)); SE = np.empty((len(grid), H21))
    for i, l0 in enumerate(grid):
        j = np.zeros(inner); lam = np.full(inner, l0)
        for h in range(H21):
            N = rng.poisson(lam / D)
            size = np.zeros(inner)
            idx = np.nonzero(N)[0]
            if len(idx):
                size[idx] = rng.gamma(N[idx], cfg["muJ"])   # sum of N exponentials
            j = j * dJ + size
            lam = cfg["lam0"] + (lam - cfg["lam0"]) * dL + a * N
            e = np.exp(j)
            G[i, h] = e.mean(); SE[i, h] = e.std() / np.sqrt(inner) / e.mean()
    return grid, G, float(SE.max())


def rough_gaussian(beta, sdl, paths, n, rng):
    k = np.arange(KLEN)
    K = (k + 0.5) ** (H - 0.5) * np.exp(-beta * k / D)
    K *= sdl / np.sqrt((K ** 2).sum())
    eps = rng.standard_normal((paths, n + KLEN))
    Lf = n + 2 * KLEN
    fe = np.fft.rfft(eps, Lf, axis=1)
    conv = lambda ker: np.fft.irfft(fe * np.fft.rfft(ker, Lf), Lf, axis=1)[:, KLEN:KLEN + n]  # noqa: E731
    G = conv(K)
    cum2 = np.cumsum(K ** 2)
    EG = np.empty((paths, n, H21))
    for h in range(1, H21 + 1):
        kh = np.zeros(KLEN); kh[:KLEN - h] = K[h:]
        EG[:, :, h - 1] = np.exp(conv(kh) + cum2[h - 1] / 2)
    return G, EG


def simulate(cfg, par, paths, years, rng, with_expectation):
    n = BURN + years * D + H21
    G, EG = rough_gaussian(par[0], par[1], paths, n, rng)
    J, L = jumps(cfg, paths, n, rng)
    mu = np.log(0.04)
    V = np.exp(mu + G + J)
    if not with_expectation:
        return V, np.ones_like(V), None
    grid, gt, se = g_table(cfg, L.max(), rng)
    h = np.arange(1, H21 + 1)
    decay = np.exp(-DELTA * h / D)
    gl = np.stack([np.interp(L, grid, gt[:, i]) for i in range(H21)], axis=2)
    EPR = np.exp(mu) * np.mean(EG * np.exp(J[:, :, None] * decay) * gl, axis=2)
    return V, EPR, se


def main():
    run = HERE / "results" / datetime.now(timezone.utc).strftime("sv10_%Y%m%dT%H%M%SZ")
    run.mkdir(parents=True, exist_ok=False)
    calib, results = [], {}
    for name, cfg in CONFIGS.items():
        rows = []
        for par in GRID:
            rng = np.random.default_rng(SEED)
            V, EPR, _ = simulate(cfg, par, 10, 20, rng, with_expectation=False)
            df = stats_from_paths(V, EPR, 1.0, rng)
            sd, ac = moments(df)
            rows.append(dict(config=name, beta=par[0], sdG=par[1], sd=sd, ac=ac,
                             err=((sd - TARGET["sd"]) / TARGET["sd"]) ** 2 + ((ac - TARGET["ac"]) / TARGET["ac"]) ** 2))
        t = pd.DataFrame(rows); calib.append(t)
        best = t.loc[t.err.idxmin()]
        print(name, "best", best.to_dict(), flush=True)
        rng = np.random.default_rng(SEED + 1)
        V, EPR, se = simulate(cfg, (best.beta, best.sdG), 40, 40, rng, with_expectation=True)
        base = stats_from_paths(V, EPR, 1.0, np.random.default_rng(SEED + 2))
        sd, ac = moments(base)
        q_over_ep = float(np.median(base.y) / TARGET["med"])
        ts = tail_stats(base.assign(y=base.y / q_over_ep))
        results[name] = dict(config=cfg, beta=float(best.beta), sdG=float(best.sdG), fit_sd=sd, fit_ac=ac,
                             Q_over_EPR=q_over_ep, g_max_rel_se=se, **ts,
                             consistent_q95=bool(EMP["q95"][1] <= ts["q95"] <= EMP["q95"][2]),
                             consistent_spread=bool(EMP["spread"][1] <= ts["spread"] <= EMP["spread"][2]))
        print(name, json.dumps(results[name], default=float), flush=True)
        del V, EPR, base
    pd.concat(calib).to_csv(run / "calibration_grid.csv", index=False)
    r = results
    both = lambda k: r[k]["consistent_q95"] and r[k]["consistent_spread"]  # noqa: E731
    if any(both(k) for k in ("C1_hawkes05", "C2_hawkes08", "C3_hawkes08_big")) and r["C0_poisson"]["spread"] < EMP["spread"][1]:
        verdict = "CLUSTERING EXPLAINS"
    elif both("C0_poisson"):
        verdict = "JUMPS EXPLAIN, NOT CLUSTERING"
    elif not any(r[k]["consistent_spread"] for k in r):
        verdict = "NOT EXPLAINED"
    else:
        verdict = "PARTIAL"
    out = dict(verdict=verdict, empirical=EMP, delta=DELTA, gamma=GAMMA, models=results)
    (run / "results.json").write_text(json.dumps(out, indent=1, default=float))
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()  # noqa: E731
    (run / "manifest.json").write_text(json.dumps(dict(
        command=" ".join([Path(sys.executable).name] + sys.argv), commit=git("rev-parse", "HEAD"),
        worktree_dirty=bool(git("status", "--porcelain")), utc=datetime.now(timezone.utc).isoformat(), seed=SEED,
        grid=GRID, configs=CONFIGS, python=sys.version, platform=platform.platform(), processor=platform.processor(),
        numpy=np.__version__, pandas=pd.__version__, prereg10_sha256=sha256(HERE / "PREREG10.md"),
        script_sha256=sha256(Path(__file__)), sv9_sha256=sha256(HERE / "sv9.py")), indent=1, default=float))
    print("VERDICT", verdict)
    print("RUN", run)


if __name__ == "__main__":
    main()
