# Test 8: is the fixed tail multiplier stable across periods?

Written 2026-12-14 after test 7 (`results/e123_20261214T151529Z`, RESULTS7.md) and before computing any
statistic below. Changes after the run go in "Deviations"; this design text is not edited.

## Hypothesis (CONJECTURED, from test 7 E3)

The tail quantiles of Y = R/Q pooled across markets are close to a constant over time (about 1.37 at the 90th
and 1.83 at the 95th, learned on 2005–2016), so a fixed multiplier of implied variance is a usable limit.

Counter-hypothesis: test 4 found the S&P 500's own tail spread widening since 1990. If the pooled constant
drifts too, a multiplier learned in one period will misprice the next, and the rolling pool is needed.

## Data and rules

`data_build/etf_panel.csv.gz`. Targets EWZ, EEM, EFA, FXI, GDX, GLD, USO, SLV, TLT. For target m, all "pooled"
quantities use the S&P 500 plus the other eight targets (as in tests 6–7).

| Rule | Definition |
|---|---|
| CONST_A | pooled empirical quantile over origins 2005-01-01 to 2010-11-30 (outcomes matured by 2010-12-31) |
| CONST_B | pooled empirical quantile over origins 2011-01-01 to 2016-11-30 |
| CONST_AB | origins 2005-01-01 to 2016-11-30 (test 7's CONST) |
| POOL | rolling 60-month pooled empirical quantile (matured only) |
| LOCAL12 | the target's own 12 months |

In 2005–2010 only TLT (2005), EFA (2008), GLD and USO (September 2009) and the S&P 500 exist, so CONST_A rests
on fewer markets and is dominated by the S&P 500, TLT and the 2008 crisis.

## Scoring periods

- P1: origins 2011-01-01 to 2016-12-31: CONST_A out of sample (forward); CONST_B and CONST_AB are in sample
  (reported for reference only).
- P2: origins 2017-01-01 to 2025-12-31: all three constants out of sample.
- P0 (backward): origins 2006-01-01 to 2010-12-31 for targets with data (TLT, EFA, GLD, USO), CONST_B only.

Loss: pinball loss at tau ∈ {0.90, 0.95} (median reported). Statistic G(A vs B) = mean over targets (and both
tail levels) of 1 − loss(A)/loss(B), on origins where all compared rules are defined. Joint circular block
bootstrap on each period's shared calendar, block 126, 1,999 draws, seed 20261223.

Also reported: the constants themselves for each tau, computed over all ten series (S&P 500 + nine), with a
block-bootstrap interval for c_A − c_B (resampling each training period's calendar, same seed); and the S&P 500's
own empirical quantiles in each period.

## Decision rule (fixed in advance; P2 only)

- UNSTABLE if CONST_A or CONST_B is worse than POOL in the tails with G < −0.02 and its joint interval below zero.
- STABLE if neither constant's tail G against POOL has an interval below zero, and the pooled 95th-percentile
  constants differ by less than 10% (|c_A − c_B| / c_B < 0.10).
- MIXED otherwise.

Secondary, no pass/fail: G(CONST_A vs POOL) on P1; G(CONST_B vs POOL) on P0; every constant against LOCAL12 on
P2; per-target results; coverage of each constant on each period.

## Known limitations

- Three training/scoring periods, each with a handful of shock episodes (2008 in A; 2011, 2015 in B; 2018,
  2020, 2022 in P2).
- CONST_A and CONST_B use different market compositions, so a difference may come from composition, not time.
- P2 has been used in tests 2–7.

## Deviations

1. The first run (`results/stab8_20261214T152631Z`, kept) gave NaN bootstrap intervals for P0. In some draws a
   target with few P0 dates (GLD, USO, from November 2009) had no resampled scored date, giving 0/0. The script
   was changed to drop such draws and report the number used (1,957 of 1,999 in P0; all 1,999 in P1 and P2).
   It was rerun as `results/stab8_20261214T152735Z`. All point estimates and every P1 and P2 number are
   identical in the two runs (checked: maximum absolute difference 0).
