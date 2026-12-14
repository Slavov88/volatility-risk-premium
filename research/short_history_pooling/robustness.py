"""EXPLORATORY checks added after the pre-registered run (see PREREG.md, Deviations).

Reads a run's saved per-date forecasts and writes exploratory_robustness.csv into that run directory:
L = 12 tail results (a) excluding origins in 2020, (b) by three-year subperiod, (c) the 2026 later sample.
Usage: python research/short_history_pooling/robustness.py results/run_...
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pilot import BLOCK, SEED, block_indices, pinball  # noqa: E402

run = Path(sys.argv[1])
out = run / "exploratory_robustness.csv"
assert not out.exists(), "refusing to overwrite"
rng = np.random.default_rng(SEED + 1)
L = 12
rows = []
for f in sorted(run.glob("forecasts_*.csv.gz")):
    market = f.name[len("forecasts_"):-len(".csv.gz")]
    df = pd.read_csv(f, parse_dates=["date"]).dropna()
    samples = {
        "2017-2025": (df.date >= "2017") & (df.date < "2026"),
        "2017-2025 ex 2020": (df.date >= "2017") & (df.date < "2026") & (df.date.dt.year != 2020),
        "2017-2019": (df.date >= "2017") & (df.date < "2020"),
        "2020-2022": (df.date >= "2020") & (df.date < "2023"),
        "2023-2025": (df.date >= "2023") & (df.date < "2026"),
        "2026": df.date >= "2026",
    }
    for name, mask in samples.items():
        d = df[mask].reset_index(drop=True)
        idx = block_indices(len(d), 1999, rng)
        for tau in (0.5, 0.9, 0.95):
            ref = pinball(d.y.values, d[f"LOCAL{L}_{tau}"].values, tau)
            for m in (f"SHRINK{L}", "POOL", "SPX"):
                diff = ref - pinball(d.y.values, d[f"{m}_{tau}"].values, tau)
                boot = diff[idx].mean(axis=1)
                rows.append(dict(market=market, sample=name, tau=tau, method=m, n=len(d),
                                 rel_gain_pct=100 * diff.mean() / ref.mean(),
                                 D=diff.mean(), D_lo=np.quantile(boot, .025), D_hi=np.quantile(boot, .975),
                                 median_D=np.median(diff), share_days_better=(diff > 0).mean()))
pd.DataFrame(rows).to_csv(out, index=False)
print("wrote", out)
