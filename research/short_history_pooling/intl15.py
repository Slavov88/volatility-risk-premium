"""Test 15 (PREREG15.md): the frozen multiplier on non-U.S. equity indices and crypto.

Usage: python research/short_history_pooling/intl15.py   (after build_intl.py)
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
from pilot import MATURITY, block_indices, kupiec, nonoverlapping, pinball, sha256  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PANEL = HERE / "data_build/intl_panel.csv"
FIXED = {0.90: 1.3708400829660639, 0.95: 1.7847582164158555}
FIXED_ES = 3.1975553691720355
EQUITY = ["VSTOXX", "VDAX", "INDIAVIX", "ASXVIX", "NIKKEIVI"]
CRYPTO = ["BTC", "ETH"]
SEED, DRAWS = 20261230, 1999


def wq_boot(y, idx, q):
    o = np.argsort(y); v = y[o]
    out = []
    for c in range(0, len(idx), 200):
        W = np.stack([np.bincount(r, minlength=len(y)) for r in idx[c:c + 200]]).astype(np.float32)[:, o]
        cw = np.cumsum(W, axis=1)
        out.append(v[(cw >= q * cw[:, -1:]).argmax(axis=1)])
    return np.concatenate(out)


def main():
    run = HERE / "results" / datetime.now(timezone.utc).strftime("intl15_%Y%m%dT%H%M%SZ")
    run.mkdir(parents=True, exist_ok=False)
    p = pd.read_csv(PANEL, parse_dates=["origin"]).sort_values(["market", "origin"])
    rng = np.random.default_rng(SEED)
    per, nov_hits = [], {}
    for m, g in p.groupby("market"):
        d = g.origin.values.astype("datetime64[D]"); y = g.rv_iv.values
        nov = nonoverlapping(d)
        r = dict(market=m, n=len(y), n_nov=len(nov), first=str(d[0]), last=str(d[-1]))
        idx = block_indices(len(y), DRAWS, rng)
        for t in (0.90, 0.95):
            hit = y <= FIXED[t]
            r[f"cov_{t}"] = float(hit.mean()); r[f"cov_nov_{t}"] = float(hit[nov].mean())
            r[f"kupiec_p_{t}"] = float(kupiec(hit[nov], t))
            b = wq_boot(y, idx, t)
            r[f"own_q{t}"] = float(np.quantile(y, t)); r[f"own_q{t}_lo"], r[f"own_q{t}_hi"] = np.quantile(b, [.025, .975]).tolist()
            nov_hits.setdefault(t, {})[m] = hit[nov]
        exc = y > FIXED[0.95]
        r["es_ratio"] = float(y[exc].mean() / FIXED_ES) if exc.any() else np.nan
        r["max_Y"] = float(y.max())
        # launch study: first 24 months, FIXED vs own expanding history
        end = d[0] + np.timedelta64(730, "D")
        lf, ll = {0.90: 0.0, 0.95: 0.0}, {0.90: 0.0, 0.95: 0.0}
        n_l = 0
        for i in np.where(d < end)[0]:
            past = y[d + MATURITY < d[i]]
            if len(past) < 20:
                continue
            n_l += 1
            for t in (0.90, 0.95):
                lf[t] += pinball(y[i], FIXED[t], t); ll[t] += pinball(y[i], np.quantile(past, t), t)
        r["launch_n"] = n_l
        r["launch_G_tail"] = float(np.mean([1 - lf[t] / ll[t] for t in (0.90, 0.95)])) if n_l else np.nan
        per.append(r)
    per = pd.DataFrame(per)
    per.to_csv(run / "per_market.csv", index=False)

    def group(ms, max_rej):
        sub = per[per.market.isin(ms)]
        rej = int((sub["kupiec_p_0.95"] < 0.05).sum())
        pooled = np.concatenate([nov_hits[0.95][m] for m in ms])
        rate = float(1 - pooled.mean())
        ok = rej <= max_rej and 0.03 <= rate <= 0.07
        return dict(rejections_95=rej, pooled_exceed_rate_95=rate, n_windows=int(len(pooled)),
                    pooled_kupiec_p_95=float(kupiec(pooled, 0.95)),
                    pooled_exceed_rate_90=float(1 - np.concatenate([nov_hits[0.90][m] for m in ms]).mean()),
                    verdict="GENERAL" if ok else "NOT GENERAL")
    out = dict(equity=group(EQUITY, 1), crypto=group(CRYPTO, 0), fixed=FIXED)
    (run / "results.json").write_text(json.dumps(out, indent=1, default=float))
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()  # noqa: E731
    (run / "manifest.json").write_text(json.dumps(dict(
        command=" ".join([Path(sys.executable).name] + sys.argv), commit=git("rev-parse", "HEAD"),
        worktree_dirty=bool(git("status", "--porcelain")), utc=datetime.now(timezone.utc).isoformat(), seed=SEED,
        draws=DRAWS, python=sys.version, platform=platform.platform(), numpy=np.__version__, pandas=pd.__version__,
        panel_sha256=sha256(PANEL), intl_manifest=json.loads((HERE / "data_build/intl_manifest.json").read_text()),
        prereg15_sha256=sha256(HERE / "PREREG15.md"), script_sha256=sha256(Path(__file__))), indent=1))
    pd.set_option("display.width", 250)
    cols = ["market", "n", "n_nov", "cov_0.9", "kupiec_p_0.9", "cov_0.95", "cov_nov_0.95", "kupiec_p_0.95",
            "own_q0.9", "own_q0.95", "own_q0.95_lo", "own_q0.95_hi", "es_ratio", "launch_n", "launch_G_tail"]
    print(per[cols].round(3).to_string(index=False))
    print(json.dumps(out, indent=1, default=float))
    print("RUN", run)


if __name__ == "__main__":
    main()
