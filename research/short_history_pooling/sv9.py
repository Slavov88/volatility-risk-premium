"""Test 9 (PREREG9.md): what Heston, log-OU and rough log-volatility models predict for the tail of R/Q.

Usage: python research/short_history_pooling/sv9.py   (after build_features.py)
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
from scipy.optimize import brentq

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pilot import block_indices, sha256  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FEATURES = HERE / "data_build/features.csv.gz"
SEED = 20261224
D = 252
H21 = 21
BURN = 2 * D
TARGET = dict(sd=0.819, ac=0.608, med=0.674)
DRAWS, BLOCK = 999, 126


# ---------------- statistics shared by data and models ----------------
def rolling_median_252(a):
    return pd.Series(a).rolling(252, min_periods=252).median().values


def stats_from_paths(V, EPR, m, rng):
    """V, EPR: (paths, days) daily annualized variance and E^P_t[R]. Returns pooled Y and per-path series."""
    P, T = V.shape
    z2 = rng.standard_normal((P, T)) ** 2
    c = np.cumsum(V * z2, axis=1)
    R = np.full((P, T), np.nan)
    R[:, :T - H21] = (c[:, H21:] - c[:, :T - H21]) / H21   # mean of v z^2 over t+1..t+21
    Q = EPR / m
    out = []
    for p in range(P):
        lq = np.log(Q[p])
        x = lq - rolling_median_252(lq)
        sl = slice(BURN, T - H21)
        out.append(pd.DataFrame(dict(path=p, logR=np.log(R[p, sl]), y=R[p, sl] / Q[p, sl], x=x[sl])))
    return pd.concat(out, ignore_index=True)


def moments(df):
    sd, ac = [], []
    for _, g in df.groupby("path"):
        sd.append(g.logR.std()); ac.append(g.logR.autocorr(H21))
    return float(np.mean(sd)), float(np.mean(ac))


def tail_stats(df):
    g = df.dropna(subset=["x"]).copy()
    g["t"] = g.groupby("path").x.transform(lambda s: pd.qcut(s, 3, labels=False))
    tq = g.groupby("t").y.quantile(.95)
    return dict(q50=float(df.y.quantile(.5)), q90=float(df.y.quantile(.9)), q95=float(df.y.quantile(.95)),
                q95_low=float(tq[0]), q95_mid=float(tq[1]), q95_high=float(tq[2]), spread=float(tq[2] - tq[0]),
                q50_low=float(g[g.t == 0].y.median()), q50_high=float(g[g.t == 2].y.median()))


def match_median(df_fn, lo, hi):
    """Find the premium parameter making the pooled median of Y equal TARGET['med']; df_fn(par) -> y array."""
    return brentq(lambda a: np.median(df_fn(a)) - TARGET["med"], lo, hi, xtol=1e-5)


# ---------------- models ----------------
def heston(kappa, nu, paths, years, rng, theta=0.04, sub=10):
    xi = nu * np.sqrt(theta)
    n = BURN + years * D + H21
    dt = 1 / (D * sub)
    v = np.full(paths, theta)
    V = np.empty((paths, n)); Vend = np.empty((paths, n))
    for t in range(n):
        acc = np.zeros(paths)
        for _ in range(sub):
            vp = np.maximum(v, 0)
            v = v + kappa * (theta - vp) * dt + xi * np.sqrt(vp * dt) * rng.standard_normal(paths)
            acc += np.maximum(v, 0)
        V[:, t] = acc / sub
        Vend[:, t] = np.maximum(v, 0)
    return V, Vend


def heston_mean(vend, kappa, theta):
    h = (np.arange(1, H21 + 1) - 0.5) / D
    w = np.exp(-kappa * h).mean()
    return theta + (vend - theta) * w


def logou(alpha, sdl, paths, years, rng, mu=np.log(0.04)):
    n = BURN + years * D + H21
    a = np.exp(-alpha / D)
    s = sdl * np.sqrt(1 - a * a)
    lv = np.empty((paths, n)); lv[:, 0] = mu + sdl * rng.standard_normal(paths)
    for t in range(1, n):
        lv[:, t] = mu + (lv[:, t - 1] - mu) * a + s * rng.standard_normal(paths)
    h = np.arange(1, H21 + 1)
    ah = np.exp(-alpha * h / D)
    var_h = sdl ** 2 * (1 - ah ** 2)
    EPR = np.mean(np.exp(mu + (lv[:, :, None] - mu) * ah + var_h / 2), axis=2)
    return np.exp(lv), EPR


def rough(beta, sdl, paths, years, rng, H=0.1, klen=2000, mu=np.log(0.04)):
    k = np.arange(klen)
    K = (k + 0.5) ** (H - 0.5) * np.exp(-beta * k / D)
    K *= sdl / np.sqrt((K ** 2).sum())
    n = BURN + years * D + H21
    eps = rng.standard_normal((paths, n + klen))
    L = n + klen + klen
    fe = np.fft.rfft(eps, L, axis=1)
    conv = lambda ker: np.fft.irfft(fe * np.fft.rfft(ker, L), L, axis=1)[:, klen:klen + n]  # noqa: E731
    lv = mu + conv(K)
    cum2 = np.cumsum(K ** 2)
    EV = np.zeros((paths, n))
    for h in range(1, H21 + 1):
        kh = np.zeros(klen); kh[:klen - h] = K[h:]
        mean_h = mu + conv(kh)          # E[log v_{t+h} | shocks up to t]
        EV += np.exp(mean_h + cum2[h - 1] / 2)
    return np.exp(lv), EV / H21


# ---------------- calibration ----------------
def calibrate(name, grid, sim, rng_seed):
    rows = []
    for par in grid:
        rng = np.random.default_rng(rng_seed)
        V, EPR = sim(par, 10, 20, rng)
        df = stats_from_paths(V, EPR, 1.0, rng)
        sd, ac = moments(df)
        err = ((sd - TARGET["sd"]) / TARGET["sd"]) ** 2 + ((ac - TARGET["ac"]) / TARGET["ac"]) ** 2
        rows.append(dict(model=name, p1=par[0], p2=par[1], sd=sd, ac=ac, err=err))
    t = pd.DataFrame(rows)
    return t, t.loc[t.err.idxmin()]


def empirical_intervals(rng):
    f = pd.read_csv(FEATURES, parse_dates=["origin"]).sort_values(["market", "origin"])
    f["x"] = f.logQ - f.groupby("market").logQ.transform(lambda s: s.rolling(252, min_periods=252).median())
    g = f.dropna(subset=["y"]).copy()
    g["t"] = np.nan
    ok = g.x.notna()
    g.loc[ok, "t"] = g[ok].groupby("market").x.transform(lambda s: pd.qcut(s, 3, labels=False))
    cal = np.unique(g.origin.values)
    pos = np.searchsorted(cal, g.origin.values)
    idx = block_indices(len(cal), DRAWS, rng)

    y = g.y.values
    lo_m, hi_m = (g.t == 0).values, (g.t == 2).values

    def wq(sel, q):  # weighted quantile per draw, in chunks to bound memory
        o = np.argsort(y[sel]); v, p = y[sel][o], pos[sel][o]
        out = []
        for c in range(0, DRAWS, 100):
            W = np.stack([np.bincount(r, minlength=len(cal)) for r in idx[c:c + 100]]).astype(np.float32)[:, p]
            cw = np.cumsum(W, axis=1)
            out.append(v[(cw >= q * cw[:, -1:]).argmax(axis=1)])
        return np.concatenate(out)
    allm = np.ones(len(y), bool)
    q95 = wq(allm, .95)
    spread = wq(hi_m, .95) - wq(lo_m, .95)
    point = dict(q95=float(np.quantile(y, .95)),
                 spread=float(np.quantile(y[hi_m], .95) - np.quantile(y[lo_m], .95)))
    return dict(q95=[point["q95"], *np.quantile(q95, [.025, .975]).tolist()],
                spread=[point["spread"], *np.quantile(spread, [.025, .975]).tolist()])


def main():
    run = HERE / "results" / datetime.now(timezone.utc).strftime("sv9_%Y%m%dT%H%M%SZ")
    run.mkdir(parents=True, exist_ok=False)
    emp = empirical_intervals(np.random.default_rng(SEED))
    print("EMPIRICAL", emp, flush=True)

    grids = {
        "heston": [(k, n) for k in (1, 2, 3, 5, 8, 12, 18, 25, 35) for n in (0.5, 0.8, 1.2, 1.6, 2.0, 2.5, 3.0, 4.0, 5.0)],
        "logou": [(a, s) for a in (1, 2, 3, 5, 8, 12, 18, 25, 35) for s in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1)],
        "rough": [(b, s) for b in (0.25, 0.5, 1, 2, 4, 8, 16) for s in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1)],
    }
    sims = {
        "heston": lambda p, P, Y, r: (lambda V, Ve: (V, heston_mean(Ve, p[0], 0.04)))(*heston(p[0], p[1], P, Y, r)),
        "logou": lambda p, P, Y, r: logou(p[0], p[1], P, Y, r),
        "rough": lambda p, P, Y, r: rough(p[0], p[1], P, Y, r),
    }
    calib, results = [], {}
    for name in ("logou", "rough", "heston"):
        t, best = calibrate(name, grids[name], sims[name], SEED)
        calib.append(t)
        print(name, "best", best.to_dict(), flush=True)
        rng = np.random.default_rng(SEED + 1)
        par = (best.p1, best.p2)
        if name == "heston":
            V, Vend = heston(par[0], par[1], 40, 40, rng)
            EP = heston_mean(Vend, par[0], 0.04)
        else:
            V, EP = sims[name](par, 40, 40, rng)
        z_rng = np.random.default_rng(SEED + 2)
        base = stats_from_paths(V, EP, 1.0, z_rng)
        sd, ac = moments(base)
        q_over_ep = np.median(base.y) / TARGET["med"]   # Q = q_over_ep * E^P[R] gives median Y = target
        df = base.assign(y=base.y / q_over_ep)            # x is unchanged by a constant factor in Q
        res = dict(params=dict(p1=par[0], p2=par[1]), fit_sd=sd, fit_ac=ac, Q_over_EPR=float(q_over_ep), **tail_stats(df))
        results[{"heston": "M1_heston_prop", "logou": "M3_logou", "rough": "M4_rough"}[name]] = res
        if name == "heston":
            theta = 0.04

            def y_for(ratio):
                ts = theta * ratio
                ks = par[0] * theta / ts
                Q = heston_mean(Vend, ks, ts)
                return stats_from_paths(V, Q, 1.0, np.random.default_rng(SEED + 2))

            scan = {r: float(np.median(y_for(r).y.values)) for r in (1.0, 1.5, 2.0, 4.0, 10.0, 100.0)}
            print("M2 median Y by theta*/theta", scan, flush=True)
            try:
                ratio = match_median(lambda a: y_for(a).y.values, 1.0, 100.0)
                matched = True
            except ValueError:   # the lambda*v premium cannot reach the target median (Deviation 1)
                ratio, matched = min(scan, key=lambda r: scan[r]), False
            df2 = y_for(ratio)
            results["M2_heston_lambda"] = dict(params=dict(kappa=par[0], nu=par[1], theta_star_over_theta=ratio,
                                                           kappa_star=par[0] / ratio),
                                               median_matched=matched, median_scan=scan,
                                               fit_sd=sd, fit_ac=ac, **tail_stats(df2))
    pd.concat(calib).to_csv(run / "calibration_grid.csv", index=False)
    for k, r in results.items():
        r["consistent_q95"] = bool(emp["q95"][1] <= r["q95"] <= emp["q95"][2])
        r["consistent_spread"] = bool(emp["spread"][1] <= r["spread"] <= emp["spread"][2])
    out = dict(empirical=emp, targets=TARGET, models=results)
    (run / "results.json").write_text(json.dumps(out, indent=1, default=float))
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()  # noqa: E731
    (run / "manifest.json").write_text(json.dumps(dict(
        command=" ".join([Path(sys.executable).name] + sys.argv), commit=git("rev-parse", "HEAD"),
        worktree_dirty=bool(git("status", "--porcelain")), utc=datetime.now(timezone.utc).isoformat(), seed=SEED,
        grids={k: [list(g) for g in v] for k, v in grids.items()}, draws=DRAWS, block=BLOCK,
        python=sys.version, platform=platform.platform(), processor=platform.processor(),
        numpy=np.__version__, pandas=pd.__version__, scipy=__import__("scipy").__version__,
        features_sha256=sha256(FEATURES), prereg9_sha256=sha256(HERE / "PREREG9.md"), script_sha256=sha256(Path(__file__))), indent=1))
    print(json.dumps(out, indent=1, default=float))
    print("RUN", run)


if __name__ == "__main__":
    main()
