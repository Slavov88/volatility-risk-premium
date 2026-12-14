# Test 9: what do standard volatility models predict for the tail of R/Q?

Written 2026-12-14 after test 8 (RESULTS8.md). The descriptive empirical targets in "Targets" were computed
before this text, to calibrate the models; no model had been simulated. Changes after the run go in
"Deviations"; this design text is not edited.

## Question

Our data show (OBSERVED) that the 90th and 95th percentiles of Y = R/Q are about 1.38 and 1.83 across
ten markets. Do standard stochastic-volatility models, calibrated to how realized variance moves, predict these
numbers? Do they predict how the tail depends on the volatility state?

The models differ in one mechanism.
- **Heston (square-root):** the volatility of variance is proportional to √v, so relative vol-of-vol is higher
  when variance is low. This predicts a heavier R/Q tail in calm states.
- **Multiplicative (log-normal) models:** relative vol-of-vol is constant, so the R/Q distribution is nearly the
  same in every state.

## Targets (pooled over the S&P 500 and 9 ETFs, all origins 2005–2025; mean of per-series values)

| Quantity | Value |
|---|---|
| sd of log R (30-day realized variance) | 0.819 |
| autocorrelation of log R at 21 sessions | 0.608 |
| median Y | 0.674 |
| q90, q95 of Y (pooled) | 1.385, 1.828 |
| q95 of Y by tercile of x (low, mid, high) | 1.628, 1.785, 2.031 |

x = log Q minus the median of log Q over the series' previous 252 sessions; terciles are per series.

## Models (all under the physical measure P; daily variance v, daily returns r = sqrt(v/252)·z, z ~ N(0,1))

R_t = (252/21) Σ_{h=1..21} r²_{t+h}, i.e. the mean of v·z² over the next 21 sessions. Q_t is the model's
risk-neutral expectation of R_t.

| Model | P dynamics | Q_t |
|---|---|---|
| M1 Heston-prop | dv = κ(θ − v)dt + ξ√v dW (full-truncation Euler, 10 substeps a day) | E^P_t[R]/m |
| M2 Heston-λ | same | risk-neutral Heston: E under κ*, θ* with κ*θ* = κθ (the standard λv premium) |
| M3 log-OU | d log v = α(μ − log v)dt + σ dW | E^P_t[R]/m |
| M4 rough log | log v_t = μ + Σ_k K_k ε_{t−k}, K_k ∝ (k + ½)^{H−½} e^{−βk}, H = 0.1, daily grid, 2,000-day kernel | E^P_t[R]/m |

E^P_t[R] uses closed forms: Heston's affine mean; log-normal conditional moments for M3 and M4 (for M4 the
conditional mean of log v is the kernel sum over past shocks, its conditional variance the sum of squared
remaining kernel weights).

## Calibration

- The R/Q distribution in M1–M2 depends only on κ and ν = ξ/√θ; in M3–M4 it does not depend on μ.
- Persistence and vol-of-vol (κ, ν; α, sd of log v; β, kernel scale) are chosen on a grid to match sd of log R
  and its 21-session autocorrelation, minimising the sum of squared relative errors. Each grid point uses 10
  paths of 20 years after a 2-year burn-in; the chosen point is re-simulated with 40 paths of 40 years.
- The premium (m in M1, M3, M4; θ*/θ in M2) is then set so that the simulated median Y is 0.674.
- Seed 20261224.

## Predictions and decision

For each calibrated model: q90 and q95 of Y; q95 of Y by tercile of x; the spread q95(high) − q95(low).
Empirical 95% intervals for q95 and the spread come from a circular block bootstrap on the shared calendar
(block 126, 999 draws, same seed).

- A model is CONSISTENT on a feature if its simulated value lies inside the empirical interval, otherwise
  INCONSISTENT.
- Features: (a) q95, (b) the tercile spread. q90 is reported.
- No model is "accepted"; this shows which mechanism the data are compatible with.

## Known limitations

- No jumps in returns or variance. Jumps would fatten the simulated tail.
- Daily discretisation of the rough kernel is crude near zero lag.
- One premium form per model; a state-dependent premium could change the tercile profile.
- The targets mix ten series with different histories; the models are single "representative" markets.
- Calibrating to two moments leaves the tail as a genuine prediction, but with only two parameters the fit
  may be imperfect; residual errors are reported.

## Deviations

1. The first run (`results/sv9_20261214T154347Z`, kept, no results) stopped at M2: with the calibrated
   kappa = 5, no theta*/theta in [1, 4] gave median Y = 0.674. Under kappa* theta* = kappa theta the premium is
   bounded (Q <= v + kappa theta T / 2 as theta* grows), so the target may be unreachable. The script now scans
   theta*/theta in {1, 1.5, 2, 4, 10, 100}, matches the median if any root exists in [1, 100], and otherwise
   reports M2 at the scanned value with the lowest median and flags it as unmatched. Nothing else changed.
2. The second run (`results/sv9_20261214T154620Z`, kept, no results.json) finished all simulations but failed to
   write results.json (a NumPy integer in the parameters is not JSON-serialisable). The write now converts with
   `default=float`. Seeds are fixed, so the rerun repeats the same simulations.
