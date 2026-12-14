# Test 4: is the S&P 500's realized/implied ratio more dispersed than ETFs'? Joint test with a pre-2017 holdout

Written 2026-12-13 after test 3 (`results/tail_20261213T212011Z`, RESULTS3.md) and before computing any
statistic below. Changes after the run go in "Deviations"; this design text is not edited.

## Hypothesis (CONJECTURED, from test 3 point estimates on 2017–2025)

Relative to its own median, the S&P 500's R/Q has a heavier upper tail than each ETF's: the ETF and S&P
distributions cross near the 90th percentile, so the ETF is higher at the centre and lower in the tail.

## Why a holdout

The pattern was found on 2017–2025 outcomes. Origins before 2017 were never used to form it (they entered
earlier pilots only as training windows for forecasts). The primary test uses only pre-2017 origins.

## Data

`data_build/etf_panel.csv.gz` (the same public vintage as pilot 2 and test 3, built by `build_panel.py`).
Each ETF/S&P pair uses all common origins from the start of the ETF's volatility index:

| ETF | Index starts | Pre-2017 common origins |
|---|---|---|
| TLT | 2005 (panel start) | 3,013 |
| EFA | 2008 | 2,267 |
| GLD, USO | Sep 2009 | 1,835 |
| EWZ, EEM, FXI, GDX, SLV | Mar 2011 | 1,460 |

## Statistics

For ETF m, on its common dates with the S&P 500: Delta_m(tau) = log q_tau(Y_m) − log q_tau(Y_SPX), Y = R/Q.

- **Primary:** dispersion gap Gamma_m = Delta_m(0.50) − Delta_m(0.95)
  = [log q_0.95 − log q_0.50]_SPX − [log q_0.95 − log q_0.50]_m. Positive means the S&P 500 is more dispersed.
  Joint statistic: Gamma_bar = mean of Gamma_m over the 9 ETFs (equal weights).
- **Secondary:** Delta_bar(tau) = mean over ETFs of Delta_m(tau) for tau in {0.50, 0.75, 0.90, 0.95, 0.975};
  Gamma at 0.90 and 0.975 instead of 0.95; each Gamma_m; the crossing level per market.

## Joint uncertainty

One circular block bootstrap on the shared calendar (all dates in the sample, block 126 sessions,
1,999 draws, seed 20261219). The same resampled calendar positions are used for every market, so the shared
S&P leg and cross-market dependence carry through to Gamma_bar. Within a draw, each pair uses only the resampled
dates on which both its series exist. 95% percentile intervals.

## Decision rule (fixed in advance)

On the **pre-2017 holdout**:
- SUPPORTED if the 95% interval of Gamma_bar lies above zero.
- CONTRADICTED if it lies below zero.
- INCONCLUSIVE otherwise.

Reported but not part of the verdict: the full sample (each pair's start to the last matured origin,
2026-11-10), 2017–2025 (the discovery sample, for comparison only), and per-market Gamma_m.

## Descriptive extension (no pass/fail)

The S&P 500's own dispersion log(q_0.95 / q_0.50) by period since 1990, from the cached Cboe SPX and VIX
histories without the 2005 cut in `public_markets.index_data`, to see whether its heavy tail is persistent.

## Known limitations

- Equal weights over markets with different sample lengths; correlated markets; one asset class (ETF options)
  on one side, index options on the other.
- The pre-2017 holdout is not a fully untouched sample: the same data were training windows in pilots 1–2,
  and I have seen the S&P 500's 2008–2016 history in general terms.
- The number of independent shock episodes remains small.

## Deviations

(none yet)
