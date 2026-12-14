# Test 3: do the upper tails of realized/implied variance match across markets?

Written 2026-12-13 after pilot 2 (`results/pilot2_20261213T211357Z`, RESULTS2.md) and before computing any
statistic below. Changes after the run go in "Deviations"; this design text is not edited.

## Claim under test (from pilot 2, OBSERVED there only through forecast coverage)

S&P-calibrated forecasts cover 17–36% of ETF outcomes at the median but 85–91% at the 90th and 95–97% at
the 95th percentile. The direct implication: in absolute units of R/Q, ETF and S&P 500 ratio
distributions differ at the centre but have about the same upper quantiles.

Note what this does **not** say: it is not a claim that the shapes q_tau / q_0.5 match. If medians differ
and upper quantiles agree, the shapes must differ.

## Statistic

For ETF m and the S&P 500 on their common origins in 2017-01-01 to 2025-12-31 (the outcome dates of
the forecast test), with Y = R/Q from `data_build/etf_panel.csv.gz`:

  Delta_m(tau) = log q_tau(Y_m) - log q_tau(Y_SPX),  tau in {0.50, 0.75, 0.90, 0.95, 0.975, 0.99}.

Unconditional empirical quantiles (numpy linear interpolation). Uncertainty: paired circular block
bootstrap over the common date index (the same blocks for both markets, which preserves cross-market
dependence), block 126 sessions, 1,999 draws, seed 20261217. 90% and 95% percentile intervals.

Targets: EWZ, EEM, EFA, FXI, GDX, GLD, USO, SLV, TLT (as in pilot 2).

## Decision rule (fixed in advance)

Equivalence margin: |Delta| <= 0.10 (about 10% in the quantile). Rationale: well under EWZ's median gap
in the paper (log 0.754/0.499 ≈ 0.41 early, log 0.639/0.561 ≈ 0.13 late) and roughly the size of
quantile error a risk desk could absorb. Fixed before seeing the statistics.

- **Centre differs** if Delta(0.50) > 0 with the 95% interval above zero in at least 5 of 9 targets.
- **Tail equivalent at tau** if the 90% interval of Delta(tau) lies inside [-0.10, 0.10] (two one-sided
  tests at 5%) in at least 5 of 9 targets.
- **Tail different at tau** if the 95% interval of Delta(tau) excludes zero in at least 5 of 9 targets.

Verdict:
- SUPPORTED: the centre differs, and the tail is equivalent at both tau = 0.90 and tau = 0.95.
- CONTRADICTED: the tail differs at tau = 0.90 or tau = 0.95.
- INCONCLUSIVE: anything else (including a lack of power to show equivalence).

## Secondary (descriptive, no pass/fail)

1. Delta(tau) excluding 2020 origins, and in 2017–2019, 2020–2022, 2023–2025.
2. The crossing level tau* where Delta changes sign, per target.
3. Mechanism check: co-exceedance. For each target, the share of the S&P 500's dates above its own
   95th percentile on which the target is also above its own 95th percentile, against 5% under independence.
   This asks whether the upper tail is driven by shared global shocks.
4. Sensitivity of the verdict to margins 0.05 and 0.15.

## Known limitations

- Overlapping 30-day outcomes: about 12 independent windows a year. Tail quantiles at 0.975 and 0.99 rest on
  a handful of episodes; they are reported but not used in the verdict.
- One period; nine correlated markets; FXI, GDX and SLV have shorter common samples (data gap 2022–2025).
- Unconditional quantiles over 2017–2025 differ from the rolling five-year windows used for forecasting.

## Deviations

1. In `results/tail_20261213T212011Z/co_exceedance.csv` the bootstrap intervals for FXI, GDX and SLV are empty (NaN): a few resamples contain no S&P tail day. After the run, the intervals were recomputed over non-empty resamples, with the number of S&P tail episodes added (`exploratory_co_exceedance_nonempty.csv`, seed 20261218). This is exploratory.
2. Not a deviation, but a design error: the interval width needed for the ±0.10 equivalence test was not checked before pre-registration. The median 90% half-width at tau = 0.95 turned out to be 0.39, so the equivalence test had essentially no power.
