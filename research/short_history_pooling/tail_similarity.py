"""Test 3 (PREREG3.md): log quantile gaps of R/Q between each ETF and the S&P 500.

Usage: python research/short_history_pooling/tail_similarity.py   (after build_panel.py)
Writes a new directory results/tail_<UTC>/; nothing is overwritten.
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

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PANEL = HERE / "data_build/etf_panel.csv.gz"
TARGETS = ["EWZ", "EEM", "EFA", "FXI", "GDX", "GLD", "USO", "SLV", "TLT"]
TAUS = np.array([0.50, 0.75, 0.90, 0.95, 0.975, 0.99])
BLOCK, DRAWS, SEED, MARGIN = 126, 1999, 20261217, 0.10
SAMPLES = {
    "2017-2025": ("2017-01-01", "2025-12-31", None),
    "2017-2025 ex 2020": ("2017-01-01", "2025-12-31", 2020),
    "2017-2019": ("2017-01-01", "2019-12-31", None),
    "2020-2022": ("2020-01-01", "2022-12-31", None),
    "2023-2025": ("2023-01-01", "2025-12-31", None),
}


def circular_blocks(n, rng):
    nb = int(np.ceil(n / BLOCK))
    starts = rng.integers(0, n, size=(DRAWS, nb))
    return ((starts[:, :, None] + np.arange(BLOCK)) % n).reshape(DRAWS, -1)[:, :n]


def main():
    p = pd.read_csv(PANEL, parse_dates=["origin"])
    wide = p.pivot(index="origin", columns="market", values="rv_iv").sort_index()
    run = HERE / "results" / datetime.now(timezone.utc).strftime("tail_%Y%m%dT%H%M%SZ")
    run.mkdir(parents=True, exist_ok=False)
    rng = np.random.default_rng(SEED)
    rows, coex = [], []
    for sample, (a, b, drop_year) in SAMPLES.items():
        for m in TARGETS:
            d = wide.loc[a:b, ["SPX", m]].dropna()
            if drop_year:
                d = d[d.index.year != drop_year]
            if len(d) < 2 * BLOCK:
                continue
            ys, ym = d.SPX.values, d[m].values
            gap = np.log(np.quantile(ym, TAUS)) - np.log(np.quantile(ys, TAUS))
            idx = circular_blocks(len(d), rng)
            boot = np.log(np.quantile(ym[idx], TAUS, axis=1)) - np.log(np.quantile(ys[idx], TAUS, axis=1))
            for j, tau in enumerate(TAUS):
                bj = boot[j]
                rows.append(dict(sample=sample, market=m, n=len(d), first=str(d.index.min().date()), last=str(d.index.max().date()),
                                 tau=tau, q_target=np.quantile(ym, tau), q_spx=np.quantile(ys, tau), delta=gap[j],
                                 lo95=np.quantile(bj, .025), hi95=np.quantile(bj, .975),
                                 lo90=np.quantile(bj, .05), hi90=np.quantile(bj, .95)))
            if sample == "2017-2025":
                hs, hm = ys > np.quantile(ys, .95), ym > np.quantile(ym, .95)
                bs = [(hm[i][hs[i]]).mean() for i in idx]
                coex.append(dict(market=m, n=len(d), spx_tail_days=int(hs.sum()), co_exceedance=hm[hs].mean(),
                                 lo95=np.quantile(bs, .025), hi95=np.quantile(bs, .975), independence=0.05,
                                 corr_log_ratio=np.corrcoef(np.log(ys), np.log(ym))[0, 1]))
    res = pd.DataFrame(rows)
    res.to_csv(run / "quantile_gaps.csv", index=False)
    pd.DataFrame(coex).to_csv(run / "co_exceedance.csv", index=False)

    def verdict(margin):
        main = res[res["sample"] == "2017-2025"]
        at = lambda t: main[np.isclose(main.tau, t)]  # noqa: E731
        centre = int((at(0.5).lo95 > 0).sum())
        equiv = {t: int(((at(t).lo90 >= -margin) & (at(t).hi90 <= margin)).sum()) for t in (0.9, 0.95)}
        differ = {t: int(((at(t).lo95 > 0) | (at(t).hi95 < 0)).sum()) for t in (0.9, 0.95)}
        if differ[0.9] >= 5 or differ[0.95] >= 5:
            v = "CONTRADICTED"
        elif centre >= 5 and equiv[0.9] >= 5 and equiv[0.95] >= 5:
            v = "SUPPORTED"
        else:
            v = "INCONCLUSIVE"
        return dict(margin=margin, centre_differs=centre, tail_equivalent=equiv, tail_differs=differ,
                    n_targets=int(len(at(0.5))), verdict=v)

    out = dict(primary=verdict(MARGIN), sensitivity=[verdict(0.05), verdict(0.15)])
    (run / "verdict.json").write_text(json.dumps(out, indent=1))
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True).stdout.strip()  # noqa: E731
    (run / "manifest.json").write_text(json.dumps(dict(
        command=" ".join([Path(sys.executable).name] + sys.argv), commit=git("rev-parse", "HEAD"),
        worktree_dirty=bool(git("status", "--porcelain")), utc=datetime.now(timezone.utc).isoformat(),
        seed=SEED, draws=DRAWS, block=BLOCK, margin=MARGIN, taus=TAUS.tolist(), targets=TARGETS,
        python=sys.version, platform=platform.platform(), numpy=np.__version__, pandas=pd.__version__,
        panel_sha256=sha256(PANEL), prereg3_sha256=sha256(HERE / "PREREG3.md"), script_sha256=sha256(Path(__file__))), indent=1))
    print("RUN", run)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
