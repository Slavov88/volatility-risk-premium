# Tests 13 and 14: tail severity (expected shortfall) and asset-class universality of the fixed limit

Written 2026-12-14 after test 12 (RESULTS12.md) and before computing any statistic below. Changes after the run
go in "Deviations"; this design text is not edited.

Common: Y = R/Q from `data_build/etf_panel.csv.gz` for the S&P 500 and 9 ETFs. Training = origins up to
2016-11-30; test = origins 2017-01-01 to 2025-12-31. Circular block bootstrap on the test calendar, block 126,
1,999 draws, seed 20261228 (test 13) and 20261229 (test 14).

## Test 13: expected shortfall of a short variance swap

A short variance swap struck at Q loses (Y − 1) per unit of strike. Forecast the pair (v, e) = 95% VaR and
expected shortfall of Y (e = E[Y | Y > v]).

| Rule | v | e |
|---|---|---|
| FIXED | pooled training q95 of Y (all 10 series) | pooled training mean of Y above v |
| POOL | rolling 60-month pooled q95 (S&P 500 + other 8, target excluded; for the S&P 500, the 9 ETFs) | mean above it, same window |
| LOCAL12, LOCAL60 | own 12 / 60 months | same window; needs at least 5 observations above v, otherwise undefined |

- **Score:** FZ0 loss (Patton, Ziegel and Chen 2019) for the lower tail of X = −Y at α = 0.05, with
  VaR_x = −v and ES_x = −e:
  FZ0 = −1{x ≤ VaR_x}(VaR_x − x)/(α ES_x) + VaR_x/ES_x + log(−ES_x) − 1. Lower is better.
- Statistic D(A vs B) = mean over series of [mean FZ0(B) − mean FZ0(A)], on origins where both rules are defined.
  Positive means A is better.
- Also reported: ES calibration ratio = mean of Y over exceedances / mean of e over exceedances (1 = calibrated);
  the fixed e.
- **Decision:**
  - PASS if D(FIXED vs LOCAL12) has a 95% interval above zero and D(FIXED vs POOL) has an interval that is not
    entirely below zero.
  - FAIL otherwise.

## Test 14: is the multiplier the same across asset classes?

Groups: EQUITY = S&P 500, EWZ, EEM, EFA, FXI; COMMODITY = GLD, SLV, USO, GDX; BOND = TLT.

- Training multiples c_g(tau) for tau ∈ {0.90, 0.95}: pooled training quantile of Y within group g.
  Bootstrap intervals for differences between groups resample the training calendar (block 126, weighted quantiles).
- Cross-application on the test period: for each group g and each other source s ∈ {other groups, ALL}, the
  loss of using c_s on group g's series against using c_g. Statistic: mean over g's series and both taus of
  1 − loss(c_s)/loss(c_g), with joint bootstrap intervals. Also coverage.
- **Decision:**
  - UNIVERSAL if (a) every pairwise training difference in c(0.95) has an interval including zero, and (b) no
    cross-application is significantly worse than the group's own constant (no interval entirely below zero).
  - GROUP-SPECIFIC otherwise.

## Known limitations

- BOND is a single series (TLT). COMMODITY includes GDX, an equity fund of gold miners.
- Test 13's ES estimates rest on about 5% of observations in each window; LOCAL12 often has few exceedances.
- The 2017–2025 sample has been used before (not for these statistics).

## Deviations

(none yet)
