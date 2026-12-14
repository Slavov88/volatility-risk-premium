# Pilot 2 results: nine ETF volatility indices, no U.S. equity duplicates

Run `results/pilot2_20261213T211357Z`. Design and kill rule: [PREREG2.md](PREREG2.md). Pilot 1: [RESULTS.md](RESULTS.md).

Reproduce:
1. `cd paper/transfer/replication && python public_markets.py ../../../research/short_history_pooling/data_cache ../../../research/short_history_pooling/data_build`. It downloads public Cboe and Yahoo Finance closes. The script stops on the two unavailable series, but by then the cache is complete. Public vendor files can change, so check `data_build/panel_manifest.json` for the hashes of the vintage used here.
2. `python research/short_history_pooling/build_panel.py`
3. `python research/short_history_pooling/pilot2.py` (about 2 minutes on the recorded machine)

Downloaded vendor files and the derived panel are kept out of git (`.gitignore`), in line with the project's policy of not redistributing bulk vendor prices.

## Data checks — COMPUTATIONALLY VERIFIED

- On the fresh panel, the paper's five-year median rule reproduces the committed `market_screen.json` exactly for all nine targets (dates, U.S. hits, local hits).
- XLE (VXXLE) and FXE (EVZ) could not be downloaded: Cboe returned 403 and FRED refused the connection, on two attempts.

## Pre-registered verdict — OBSERVED: survives

SHRINK(12) beats LOCAL(12) at both the 90th and 95th percentiles, with block intervals above zero, in **6 of 9** targets (EFA, EWZ, FXI, GDX, TLT, USO); 5 were required. EEM fails at the 90th (+3.5%, interval includes zero), GLD at both, SLV at both.

Pilot 1's weakness is addressed: no U.S. equity index other than the S&P 500 is a target or in a pool.

## Main pattern, 2017–2025 — OBSERVED

Gain of SHRINK(L) over LOCAL(L) in mean pinball loss (number of the 9 targets with interval above zero):

| L (months) | 6 | 12 | 24 | 36 | 60 |
|---|---|---|---|---|---|
| Median | +0.9 to +7.6% (8) | +1.0 to +5.9% (6) | −0.5 to +6.3% (4) | −0.6 to +5.5% (3) | −0.0 to +1.9% (1) |
| 90th percentile | +13.0 to +25.1% (9) | +2.7 to +9.6% (6) | +0.2 to +3.6% (5) | −0.3 to +2.0% (3) | −0.3 to +1.6% (3) |
| 95th percentile | +12.1 to +23.1% (9) | +4.6 to +21.1% (7) | +1.1 to +10.6% (8) | −0.1 to +3.8% (2) | −0.4 to +2.5% (1) |

The gain shrinks with local history and is much larger in the tail, as in pilot 1.
Like pilot 1, it is insurance-like: at the 95th percentile SHRINK(12) wins on only 32–54% of days and gains mostly by avoiding large under-forecasts.

## The more important finding: S&P history misses the centre but not the tail — OBSERVED

S&P-calibrated forecast coverage on each ETF, 2017–2025 (targets 50 / 90 / 95%):

| | EEM | EFA | EWZ | FXI | GDX | GLD | SLV | TLT | USO |
|---|---|---|---|---|---|---|---|---|---|
| Median | 32.6 | 36.0 | 27.5 | 19.2 | 16.8 | 26.2 | 28.5 | 23.3 | 36.4 |
| 90th | 89.5 | 88.6 | 90.5 | 85.3 | 89.2 | 88.8 | 89.1 | 90.5 | 88.0 |
| 95th | 95.6 | 95.1 | 96.0 | 94.9 | 96.0 | 95.6 | 95.4 | 97.1 | 96.7 |

Against each ETF's own five-year history, S&P calibration is significantly worse at the median in 7 of 9 (−3.4% to −15.9%). In the tail it is indistinguishable in 8 of 9 at each level (significantly worse only for EWZ at the 90th, −2.1%, and EFA at the 95th, −3.0%).

Interpretation (CONJECTURED, not tested): across these markets, the ratio of realized to implied variance differs mainly in its typical level, while its upper tail, relative to implied variance, looks similar. If that holds, the paper's headline result is specific to the centre of the distribution, and a desk can borrow S&P history for tail risk limits on short-history ETFs.

At L = 12, compared directly with SHRINK (exploratory, `exploratory_method_pairs.csv`), neither SHAPE (centre local, tail shape from the pool), POOL nor plain SPX is significantly different at the 90th or 95th percentile, with one exception: POOL beats SHRINK at the 95th for GDX (+8.5%). Point estimates at the 95th favour POOL in 7 of 9 targets and SHAPE in 8 of 9. This suggests that with one year of history, n0 = 12 still gives local data too much weight in the tail. The pilot cannot separate the three borrowing rules.

## Threat: the 2026 later sample does not confirm — OBSERVED, exploratory

On 216 dates in 2026 (about 7 independent windows per market), SHRINK(12) vs LOCAL(12) is mixed: at the 95th percentile, 2 significant gains (EEM, SLV) and 2 significant losses (FXI, TLT, where SHRINK covers 100% and is too conservative). GDX under-covers under every borrowing rule and under LOCAL(60): 95th-percentile coverage is 75.5–86.6%. 2026 is too short to overturn 2017–2025, but it does not support it either.

## Status

- **Confirmed (OBSERVED, two pre-registered pilots, 15 market series, one period):** for short local histories, pooling improves tail quantile forecasts of realized/implied variance, and the benefit is gone by about three years of history.
- **Most interesting result:** S&P calibration is wrong at the centre but about right in the tail, on all nine ETFs. This is new relative to the paper.
- **Unresolved:** the 2026 out-of-sample evidence; whether the tail similarity survives a proper test of distributional equality; how this compares with HAR-RV or quantile-regression baselines; whether n0 = 12 is reasonable (not tuned).

## Next highest-value experiments

1. **Test the tail-similarity claim directly:** compare the distributions of R/Q above their medians across markets (for example, quantile ratios q_tau / q_0.5 with block-bootstrap intervals). It is cheap and uses the existing panel.
2. **Stronger baselines:** HAR-RV and quantile regression of realized variance on implied variance, using daily prices already in the cache.
3. **Choose n0 out of sample** on pre-2017 origins, then re-evaluate 2017–2025 once.
4. Rerun on 2026–2027 data as it matures, as a genuine holdout.

## Update after test 3

[RESULTS3.md](RESULTS3.md) tests the "misses the centre but not the tail" reading directly. The verdict is inconclusive for lack of power. The point estimates suggest the distributions cross near the 90th percentile and the S&P 500 has the heavier upper tail, so S&P calibration is conservative above about the 90th percentile rather than matching. The conjectured interpretation above is superseded; the coverage figures stand.
