# Short-history pooling pilot: results

Run `results/run_20261213T210449Z` (pre-registered design in [PREREG.md](PREREG.md); base commit `a3d92ad`, uncommitted pilot code recorded by SHA-256 in `manifest.json`).
Command: `python research/short_history_pooling/pilot.py` (1,999 block-bootstrap draws, block 126, seed 20261213). Runtime about 90 s on the recorded machine.
Exploratory follow-up: `python research/short_history_pooling/robustness.py results/run_20261213T210449Z`.

## Sanity check — COMPUTATIONALLY VERIFIED

On EWZ at the median with five-year windows, the pilot's independent windowing reproduces the paper on the same 2,262 dates: U.S. coverage 27.54%, local 55.88% (paper: 27.5 and 55.9).

## Pre-registered verdict — OBSERVED: survives, narrowly

SHRINK(12) beats LOCAL(12) at both the 90th and 95th percentiles, with block intervals above zero, in 4 of 6 markets (EWZ, dow, nasdaq, russell). The threshold was 3.

How much weight the verdict deserves:
- dow, nasdaq and russell are U.S. equity indices whose closest relative, the S&P 500, sits in every pool. Their passes are close to borrowing their own market.
- Among the three non-U.S.-equity markets, only EWZ passes. EEM passes at the 95th percentile (+15.0%) but not the 90th (+3.3%, interval includes zero). GLD passes neither at L = 12.
- With six correlated markets and two quantiles, the verdict is a reason to continue, not a result.

## Main pattern — OBSERVED

Gain in mean pinball loss of SHRINK(L) over LOCAL(L), 2017–2025 (* = 95% interval above zero):

| L (months) | 6 | 12 | 24 | 36 | 60 |
|---|---|---|---|---|---|
| Median, range across markets | +3.8 to +7.1% | +0.9 to +3.7% | +0.3 to +1.2% | ≈0 | ≈0 |
| 95th pct, range across markets | +18 to +23%, all * | +5.5 to +20.6%, 5 of 6 * | +0.8 to +6.3% | ≈0 | ≈0 |

1. **The benefit falls with history length** and is gone by 36 months, consistent with the hypothesis.
2. **The benefit is much larger in the upper tail** than at the median: at 12 months, EWZ gains +1.5% at the median and +20.6% at the 95th percentile.
3. **Short local histories under-cover the tail.** LOCAL(12) covers 90.3–92.6% at the 95th percentile; SHRINK(12) covers 92.3–95.0%.
4. **U.S. calibration fails at the center but not in the tail.** With five-year windows, S&P-calibrated forecasts for EWZ cover 27.5% at the median (target 50) but 90.5% at the 90th and 96.0% at the 95th percentile. The paper's headline miscalibration is a median phenomenon. This is the most interesting new observation and the paper does not report it.
5. **Options carry most of the information.** The option-free EWZ baseline (trailing variance times a historical R/b quantile) is 8–29% worse than LOCAL in every cell, with intervals below zero in 13 of 15 (the exceptions are the 95th percentile at 12 and 36 months). Caveat: trailing variance is a weak physical model; a HAR-RV baseline needs daily data.

## Threats found in the exploratory checks — OBSERVED

- **The tail gains are insurance-like.** At the 95th percentile, SHRINK(12) wins on only 38% of EWZ days (40–52% elsewhere); its mean gain comes from avoiding large under-forecasts in a few turbulent episodes.
- **They do not rest only on 2020.** Excluding 2020 origins, EWZ's 95th-percentile gain is +18.1% (interval above zero), and EEM's +12.1%.
- **They are period-dependent.** For EWZ: +16.2% in 2017–2019, +22.9% in 2020–2022, −1.3% in 2023–2025.
- **2026 breaks every method's tail calibration.** EWZ 90th-percentile coverage is 80.0% under SHRINK(12); no 2026 tail gain for EWZ or EEM has an interval above zero. 215 dates is a short sample.

## What this does and does not establish

- Established for these six markets and this period only: shrinking short local tail quantiles toward a cross-market pool lowered pinball loss, mostly by avoiding large misses.
- Not established: that it holds for markets unlike the S&P 500 in general (GLD fails, EEM is mixed), that n0 = 12 is a good choice (not tuned, by design), or that it beats a HAR-RV or quantile-regression baseline.

## Next highest-value experiments

1. **Pool without U.S. equity duplicates.** Rerun with nasdaq, dow and russell removed from the target set and the pools, and add the eight ETF volatility indices from `public_markets.py` (GDX, XLE, FXI, USO, EFA, TLT, FXE, SLV). This is the test that matters; the current pass rests on EWZ alone.
2. **Explain finding 4.** Compare the full distribution of R/Q across markets: if the tails line up while the centers differ, a location-scale transfer (borrow the shape, estimate the center locally) should beat both rules.
3. **Stronger baselines.** HAR-RV quantile regression on daily data; a quantile regression of R on Q.
4. **Choosing n0 out of sample**, on pre-2017 origins only, and a sensitivity grid.
