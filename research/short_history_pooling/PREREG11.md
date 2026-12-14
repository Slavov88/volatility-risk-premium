# Test 11: is the heavier R/Q tail in stressed states real out of sample?

Written 2026-12-14 after test 10 (RESULTS10.md) and before computing any statistic below. Changes after the run
go in "Deviations"; this design text is not edited.

## Hypothesis (CONJECTURED)

Tests 9–10 found, on all 2005–2025 data with full-sample tercile cut points, that q95 of Y = R/Q is higher when
implied variance is high relative to its past year: spread +0.40 [+0.02, +1.18]. No volatility model reproduced it.
Test 7 found no forecasting gain from a related state-conditional pool. If the pattern is real, it should
appear on 2017–2025 with cut points fixed before 2017. It should also improve a fixed-multiplier limit.

## Data and definitions

- `data_build/features.csv.gz`: Y = R/Q and log Q for the S&P 500 and the 9 ETFs (EWZ, EEM, EFA, FXI, GDX, GLD,
  USO, SLV, TLT).
- State x_t = log Q_t − median of log Q over the series' 252 most recent sessions up to t (past data only).
- Cut points: per series, the 1/3 and 2/3 quantiles of x over its origins up to 2016-11-30 ("calm", "middle",
  "stressed").
- Test period: origins 2017-01-01 to 2025-12-31.

## Statistics

1. **Spread S** = pooled q95 of Y in the stressed third minus the calm third, test period, 10 series.
   Also at q90.
2. **Forecast gain G:**
   - CONST: one pooled empirical quantile of Y over all 10 series, origins up to 2016-11-30.
   - STATE: the same, computed separately within each state third (by the pre-2017 cut points).
   - G = mean over the 10 series and tau ∈ {0.90, 0.95} of 1 − loss(STATE)/loss(CONST), using pinball loss
     on the test period. Positive means the state-dependent limit is better.
   - Both rules are learned entirely before 2017 and are fixed numbers within a state.
3. Joint uncertainty: circular block bootstrap on the shared calendar of test-period origins (block 126, 1,999
   draws, seed 20261226). Quantile spreads use bootstrap weights on dates.
4. Reported, not part of the decision: the pre-2017 spread (in sample for the cut points); per-series G;
   coverage of each rule in each state.

## Decision rule (fixed in advance)

- **REAL** if the 95% intervals of both S (q95) and G lie above zero.
- **PATTERN ONLY** if S's interval lies above zero but G's does not.
- **NOT REPLICATED** if S's interval includes zero or lies below it.

## Known limitations

- 2017–2025 has been used in earlier tests, though never with these cut points or this rule.
- The terciles differ in composition across series and time; shock episodes (2018, 2020, 2022) dominate the
  stressed third.
- FXI, GDX and SLV have no data from early 2022 to September 2025.

## Deviations

(none yet)
