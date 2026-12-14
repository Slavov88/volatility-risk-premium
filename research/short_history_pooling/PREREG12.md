# Test 12: the frozen fixed limit on three holdouts never used to set it

Written 2026-12-14 after test 11 (RESULTS11.md) and before computing any statistic below. Changes after the run go
in "Deviations"; this design text is not edited.

## The frozen rule

FIXED: the limit for next month's realized variance is c_tau × current implied variance, with
**c_0.90 = 1.3708 and c_0.95 = 1.7848**. These are the pooled empirical quantiles of Y = R/Q over the S&P 500 and
9 ETFs, origins up to 2016-11-30 (`results/state11_20261214T163038Z/results.json`). They are frozen now.

## Holdouts

| Holdout | Data | Why it is out of sample |
|---|---|---|
| H1: 2026 | all 10 series, origins 2026-01-01 to 2026-11-10 (`etf_panel.csv.gz`) | after every training window. 2026 appeared only in pilot 2's exploratory check of other rules |
| H2: SMH, a new market | VXSMH and SMH, origins 2025-09-16 to 2026-11-10 (291) | never used in any test; its volatility index started in September 2025, so this is a real short-history market |
| H3: S&P 500, 1990–2004 | `joint_tail.spx_long()`, origins 1990-01-02 to 2004-12-31 | before every training window (the frozen constants start in 2005) |

## Comparators

- POOL: rolling 60-month pooled quantile (S&P 500 plus the 9 ETFs; for a target in the pool, the target is
  excluded), matured observations only. H1 and H2.
- LOCAL: the target's own matured history (expanding from its first origin for SMH; 12 months for H1),
  at least 20 observations. H1 and H2.
- H3 has no pool before 2005; LOCAL60 (S&P own 60 months) is the comparator there.

## Primary decision (coverage of FIXED at the 95% level)

For each holdout, count exceedances of FIXED's 95% limit on nonoverlapping origins (first origin, then the
first at least 30 days later; pooled over series in H1) and apply the Kupiec test.

- **PASS** if no holdout rejects at 5%.
- **FAIL** if any rejects. Report which, and the direction (too many or too few exceedances).

## Secondary (no pass/fail)

- 90% level coverage, same test.
- Pinball loss of FIXED vs POOL and vs LOCAL. Mean over series and tau ∈ {0.90, 0.95} of 1 − loss(FIXED)/loss(X),
  with a circular block bootstrap on each holdout's calendar (block 63 sessions because the holdouts are short,
  1,999 draws, seed 20261227).
- Daily coverage rates; worst overshoot Y/limit.

## Known limitations

- H1 has about 216 origins per series (about 7–8 nonoverlapping windows each); 2026 overlaps the pilot-2
  exploratory check.
- H2 is one market with about 14 nonoverlapping windows: low power.
- H3 is one market; the VIX before 2003 used the same Cboe history as the paper's sources.

## Deviations

(none yet)
