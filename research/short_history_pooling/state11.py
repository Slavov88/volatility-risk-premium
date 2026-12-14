"""Test 11 (PREREG11.md): out-of-sample check of the heavier R/Q tail in stressed states.

Usage: python research/short_history_pooling/state11.py   (after build_features.py)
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
from pilot import block_indices, pinball, sha256  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FEATURES = HERE / "data_build/features.csv.gz"
SEED, DRAWS = 20261226, 1999
TRAIN_END = pd.Timestamp("2016-11-30")
T0, T1 = pd.Timestamp("2017-01-01"), pd.Timestamp("2025-12-31")
TAUS = (0.90, 0.95)
SERIES = ["SPX", "EWZ", "EEM", "EFA", "FXI", "GDX", "GLD", "USO", "SLV", "TLT"]


def main():
    run = HERE / "results" / datetime.now(timezone.utc).strftime("state11_%Y%m%dT%H%M%SZ")
    run.mkdir(parents=True, exist_ok=False)
    f = pd.read_csv(FEATURES, parse_dates=["origin"]).sort_values(["market", "origin"])
    f = f[f.market.isin(SERIES)].copy()
    f["x"] = f.logQ - f.groupby("market").logQ.transform(lambda s: s.rolling(252, min_periods=252).median())
    f = f.dropna(subset=["x", "y"])
    cuts = {m: np.quantile(g.x[g.origin <= TRAIN_END], [1 / 3, 2 / 3]) for m, g in f.groupby("market")}
    f["state"] = [int(np.searchsorted(cuts[m], x)) for m, x in zip(f.market, f.x)]
    train = f[f.origin <= TRAIN_END]
    test = f[(f.origin >= T0) & (f.origin <= T1)].reset_index(drop=True)

    const = {t: float(np.quantile(train.y, t)) for t in TAUS}
    state = {t: {s: float(np.quantile(train.y[train.state == s], t)) for s in range(3)} for t in TAUS}

    cal = np.unique(test.origin.values)
    pos = np.searchsorted(cal, test.origin.values)
    idx = block_indices(len(cal), DRAWS, np.random.default_rng(SEED))
    y = test.y.values

    def wq(sel, q):
        o = np.argsort(y[sel]); v, p = y[sel][o], pos[sel][o]
        out = []
        for c in range(0, DRAWS, 100):
            W = np.stack([np.bincount(r, minlength=len(cal)) for r in idx[c:c + 100]]).astype(np.float32)[:, p]
            cw = np.cumsum(W, axis=1)
            out.append(v[(cw >= q * cw[:, -1:]).argmax(axis=1)])
        return np.concatenate(out)

    hi, lo = (test.state == 2).values, (test.state == 0).values
    spreads = {}
    for q in TAUS:
        b = wq(hi, q) - wq(lo, q)
        spreads[q] = [float(np.quantile(y[hi], q) - np.quantile(y[lo], q)), *np.quantile(b, [.025, .975]).tolist()]
    pre = train
    pre_spread = {q: float(np.quantile(pre.y[pre.state == 2], q) - np.quantile(pre.y[pre.state == 0], q)) for q in TAUS}
    by_state = {q: {s: dict(test=float(np.quantile(y[(test.state == s).values], q)), train=state[q][s]) for s in range(3)}
                for q in TAUS}

    counts = np.stack([np.bincount(r, minlength=len(cal)) for r in idx])
    pt, bt, per = [], [], []
    for m in SERIES:
        sm = (test.market == m).values
        if not sm.any():
            continue
        for t in TAUS:
            qc = np.full(sm.sum(), const[t])
            qs = np.array([state[t][s] for s in test.state.values[sm]])
            vc, vs = np.zeros(len(cal)), np.zeros(len(cal))
            vc[pos[sm]] = pinball(y[sm], qc, t)
            vs[pos[sm]] = pinball(y[sm], qs, t)
            g = 1 - vs.sum() / vc.sum()
            pt.append(g); bt.append(1 - (counts @ vs) / (counts @ vc))
            per.append(dict(market=m, tau=t, n=int(sm.sum()), G=g,
                            cov_const=float((y[sm] <= qc).mean()), cov_state=float((y[sm] <= qs).mean())))
    G = [float(np.mean(pt)), *np.quantile(np.mean(bt, axis=0), [.025, .975]).tolist()]
    pd.DataFrame(per).to_csv(run / "per_series.csv", index=False)
    cov_by_state = {f"{t}": {s: dict(const=float((y[(test.state == s).values] <= const[t]).mean()),
                                     state=float((y[(test.state == s).values] <= state[t][s]).mean())) for s in range(3)}
                    for t in TAUS}

    S = spreads[0.95]
    if S[1] > 0 and G[1] > 0:
        verdict = "REAL"
    elif S[1] > 0:
        verdict = "PATTERN ONLY"
    else:
        verdict = "NOT REPLICATED"
    out = dict(verdict=verdict, spread_test=spreads, spread_pre2017_insample=pre_spread, G=G, const=const,
               state_limits=state, q_by_state=by_state, coverage_by_state=cov_by_state,
               n_test=int(len(test)), n_train=int(len(train)), state_counts_test=test.state.value_counts().sort_index().tolist())
    (run / "results.json").write_text(json.dumps(out, indent=1, default=float))
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()  # noqa: E731
    (run / "manifest.json").write_text(json.dumps(dict(
        command=" ".join([Path(sys.executable).name] + sys.argv), commit=git("rev-parse", "HEAD"),
        worktree_dirty=bool(git("status", "--porcelain")), utc=datetime.now(timezone.utc).isoformat(), seed=SEED,
        draws=DRAWS, block=126, cuts={m: c.tolist() for m, c in cuts.items()}, python=sys.version,
        platform=platform.platform(), numpy=np.__version__, pandas=pd.__version__,
        features_sha256=sha256(FEATURES), prereg11_sha256=sha256(HERE / "PREREG11.md"), script_sha256=sha256(Path(__file__))),
        indent=1))
    print(json.dumps(out, indent=1, default=float))
    print(pd.DataFrame(per).round(3).to_string(index=False))
    print("RUN", run)


if __name__ == "__main__":
    main()
