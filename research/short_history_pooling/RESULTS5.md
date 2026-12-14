# Pilot 5 results: pooling against quantile-regression baselines

Run `results/pilot5_20261213T213657Z`. Design and decision rules: [PREREG5.md](PREREG5.md) (three earlier attempts failed for lack of memory; see Deviations there).
Command: `python research/short_history_pooling/pilot5.py --workers 1` (in-process; about 45 minutes on the recorded machine).

## Pre-registered verdicts — both pass, and both are uninformative

| Question | Markets passing | Needed |
|---|---|---|
| Q1: SHRINK(12) beats local QRIV(12) and HARIV(12) in both tails | 9 of 9 | 5 |
| Q2: pooled HARIV(12) beats local HARIV(12) in both tails | 9 of 9 | 5 |

The passes say little: with 12 months of data, local quantile regressions are badly overfitted. They are worse than even the plain local ratio quantile, often by a lot (HARIV-local(12) at the 95th percentile: −31% to −461% for seven ETFs, +7.5% for GDX, and −3,754% for USO, whose 2020 oil crash wrecks a 12-month fit). Beating them is not evidence for pooling. I should have expected this when choosing the rules.

## The informative comparisons (secondary, OBSERVED)

Mean loss relative to the best method in each market and quantile, averaged over the 9 ETFs, 2017–2025 (1.000 = best):

| Method | Median | 90th | 95th |
|---|---|---|---|
| QRIV pooled (12) | 1.012 | 1.008 | **1.017** |
| Ratio POOL (no local data) | **1.008** | 1.011 | 1.020 |
| Ratio LOCAL(60) (the paper's rule, five years) | 1.011 | 1.017 | 1.028 |
| HARIV pooled (12) | 1.013 | 1.012 | 1.032 |
| QRIV local(60) | 1.014 | 1.026 | 1.054 |
| SHRINK(12) | **1.008** | 1.021 | 1.065 |
| HARIV local(60) | 1.020 | 1.037 | 1.079 |
| HAR local(60), no options | 1.104 | 1.116 | 1.125 |
| Ratio LOCAL(12) | 1.027 | 1.079 | 1.256 |

1. **Regressions add nothing over the simple ratio rule.** With five years of history, HARIV-local(60) is worse than ratio LOCAL(60) at the 95th percentile in all 9 ETFs (significant in 4) and QRIV-local(60) is mostly indistinguishable (significantly worse only for GDX at the 90th and SLV at the 95th). With 12 months, pooled HARIV and SHRINK(12) are mostly not significantly different; the two significant tail differences (USO at the 90th, GDX at the 95th) both favour pooled HARIV. With daily-close data, recent realized variance does not improve on implied variance plus an empirical ratio quantile.
2. **Options carry the information.** HARIV beats option-free HAR at the median in all 9 ETFs at 60 months (8 significant). The option-free model is the worst of the 60-month methods.
3. **Borrowing works about as well as five years of local data.** The pooled ratio rule, which uses none of the target's own history, is within 1–2% of the best method at every quantile, and slightly ahead of LOCAL(60) on average.
4. **Shrinkage is not the best way to borrow.** In the tail, ratio POOL and pooled QRIV beat SHRINK(12) (1.017–1.020 vs 1.065). Consistent with pilot 2: n0 = 12 still gives one year of local data too much weight.

## What changes

- The pooling result now stands against regression baselines, but in a narrower form: pooled forecasts are as good as anything tested. That holds with only 12 months of local data, and even against five years of it. Status: OBSERVED, one period, nine correlated ETFs.
- The simple ratio rule is a strong baseline. The paper's choice of a median ratio is vindicated against HAR and quantile-regression alternatives on daily data.
- Remaining caveats: daily close-to-close realized variance (intraday HAR could do better), monthly refits, a thinned pool.
