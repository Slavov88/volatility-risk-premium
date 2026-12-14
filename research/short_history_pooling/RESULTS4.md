# Test 4 results: joint dispersion test with a pre-2017 holdout

Run `results/joint_20261213T212700Z`. Design and decision rule: [PREREG4.md](PREREG4.md). Background: [RESULTS3.md](RESULTS3.md).
Command: `python research/short_history_pooling/joint_tail.py` (about 30 seconds; one shared-calendar circular block bootstrap, block 126, 1,999 draws, seed 20261219).

## Pre-registered verdict — INCONCLUSIVE

Primary statistic: the mean over 9 ETFs of the dispersion gap Gamma = [log q95 − log q50]_SPX − [log q95 − log q50]_ETF, on pre-2017 origins.

| Sample | Gamma_bar (0.95) | 95% interval | Share of draws > 0 |
|---|---|---|---|
| **Pre-2017 holdout** (2005–2016) | **+0.12** | **[−0.05, +0.68]** | 92% |
| 2017–2025 (discovery, comparison only) | +0.50 | [+0.12, +0.87] | 99.6% |
| Full sample (2005–2026) | +0.31 | [+0.08, +0.60] | 99.6% |

In the holdout the effect is a quarter of its discovery-sample size and not significant. The full-sample significance is not independent evidence, because it includes the discovery period.

## What the holdout does confirm — OBSERVED

Mean log quantile gap, ETF minus S&P 500 (Delta_bar), pre-2017:

| Quantile | 0.50 | 0.75 | 0.90 | 0.95 | 0.975 |
|---|---|---|---|---|---|
| Delta_bar | **+0.24** | **+0.19** | **+0.14** | +0.12 | −0.06 |
| 95% interval | [+0.15, +0.35] | [+0.12, +0.26] | [+0.01, +0.25] | [−0.49, +0.29] | [−0.69, +0.44] |

1. **The centre gap replicates out of sample and across markets.** Every ETF's median R/Q is above the S&P 500's before 2017 (point estimates +0.13 to +0.53 for all 9). This extends the paper's EWZ result to nine ETFs and to a period not used to form it. It is the most robust finding of the four tests.
2. **The "S&P is conservative in the tail" reading does not replicate.** Before 2017, ETFs are significantly higher even at the 90th percentile, and the per-market crossing point moves out from about 0.89–0.94 in 2017–2025 to 0.92–0.98, with no crossing at all for EFA. Before 2017, S&P-calibrated 90th-percentile thresholds would have been too low on average. This is a counterexample to the practical reading from pilot 2 and test 3.

Per market, Gamma (0.95) in the holdout is positive for 7 of 9, about zero for FXI (−0.01) and negative for EFA (−0.11). Only TLT's interval excludes zero (+0.39 [+0.18, +0.77]).

## Why the tail result is period-specific — OBSERVED, descriptive

The S&P 500's own tail-to-median spread, log(q95 / q50) of R/Q, from the cached Cboe SPX and VIX histories:

| 1990–1999 | 2000–2007 | 2008–2016 | 2017–2025 |
|---|---|---|---|
| 0.87 | 0.95 | 1.17 | 1.42 |

It has risen in every period. The 95th percentile of R/Q went from 1.09 to 2.15 while the median stayed between 0.46 and 0.59. Relative to VIX, S&P realized variance has become much spikier in shocks without becoming higher in ordinary months. The heavier S&P tail in 2017–2025 looks like a feature of that period in the S&P, not a stable cross-market property. Status: OBSERVED (no intervals computed for this table); the cause is not investigated.

## Status

- **OBSERVED, robust (discovery sample and holdout, 9 ETFs):** ETF realized/implied ratios are higher than the S&P 500's at the centre. This is the paper's result, generalized.
- **Retired:** "S&P history gives conservative tail thresholds." True on average in 2017–2025, false before 2017.
- **New, descriptive:** the S&P 500's tail-to-median spread has risen in every period since 1990.
