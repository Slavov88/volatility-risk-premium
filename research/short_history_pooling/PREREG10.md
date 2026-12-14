# Test 10: do self-exciting variance jumps explain the heavier R/Q tail in stressed states?

Written 2026-12-14 after test 9 (RESULTS9.md, run `results/sv9_20261214T154830Z`) and before any simulation
below. Changes after the run go in "Deviations"; this design text is not edited.

## Hypothesis (CONJECTURED in RESULTS9)

Test 9: no diffusion model reproduced the data's heavier tail when implied variance is high relative to its
past year (q95 spread, stressed minus calm third, +0.40 [+0.02, +1.18]). The rough model matched the overall
q95 (1.69 vs 1.83 [1.61, 2.19]) but gave a flat spread.

Mechanism to test: jumps in variance that arrive in clusters (each jump raises the chance of more). After a jump,
implied variance is elevated and further jumps are more likely, so realized variance overshoots more often.
Poisson jumps of the same size and frequency, without clustering, should not produce this pattern. A positive
spread with Hawkes jumps but not with Poisson jumps would identify clustering as the mechanism.

## Model M5: rough log-volatility plus jumps in log variance

log v_t = G_t + J_t, with G the M4 rough Gaussian component (H = 0.1, daily grid, 2,000-day kernel) and J an
independent jump component on a daily grid (time in years, 252 days):

- J_{t+1} = J_t e^{−δ/252} + sum of the N_{t+1} jump sizes, sizes ~ Exponential(mean μJ), only upward.
- N_{t+1} ~ Poisson(λ_t / 252); λ_{t+1} = λ0 + (λ_t − λ0) e^{−γ/252} + a·N_{t+1}; branching ratio n = a/γ.
- Returns, R and the risk premium (Q = E^P_t[R] / m, m set so median Y = 0.674) as in test 9.
- E^P_t[v_{t+h}] = E[e^{G_{t+h}} | past] · e^{J_t e^{−δh/252}} · g_h(λ_t). The first factor is in closed form
  (as M4). g_h(λ) = E[e^{new jump contributions to J_{t+h}}] is tabulated by Monte Carlo on a 40-point log grid of
  λ (20,000 inner paths each) and interpolated linearly.

Fixed: δ = 252·ln2/10 (jumps in log variance halve in 10 sessions), γ = 252·ln2/20 (excitation halves in 20).

| Configuration | n (clustering) | λ0 | Long-run jump rate | μJ |
|---|---|---|---|---|
| C0 Poisson | 0 | 4/yr | 4/yr | 0.5 |
| C1 Hawkes | 0.5 | 2/yr | 4/yr | 0.5 |
| C2 Hawkes | 0.8 | 0.8/yr | 4/yr | 0.5 |
| C3 Hawkes, larger jumps | 0.8 | 0.5/yr | 2.5/yr | 0.8 |

These values are illustrative, not estimated. The jump part is fixed and not tuned to the tail.

## Calibration

For each configuration, the rough component's (damping β, sd of G) is chosen on the grid
β ∈ {0.5, 1, 2, 4}/yr, sd ∈ {0.3, 0.4, …, 1.0} to match sd of log R (0.819) and its 21-session autocorrelation
(0.608), as in test 9: 10 paths × 20 years per grid point, then 40 paths × 40 years for the chosen point.
Seed 20261225.

## Predictions and decision

Same as test 9: q90, q95, q95 by tercile of x (log Q minus its 252-session rolling median), spread = q95(high) −
q95(low), compared with the empirical intervals from test 9 (q95 [1.61, 2.19]; spread [+0.02, +1.18]).

- **CLUSTERING EXPLAINS** if at least one Hawkes configuration (C1–C3) is consistent on both q95 and spread,
  and C0 (Poisson) gives a spread below the lower bound +0.02.
- **JUMPS EXPLAIN, NOT CLUSTERING** if C0 is itself consistent on both.
- **NOT EXPLAINED** if no configuration is consistent on the spread.
- **PARTIAL** otherwise (for example, a positive spread but q95 outside the interval).

## Known limitations

- Four hand-picked jump configurations; no estimation of jump parameters from the data.
- Upward-only jumps in variance; no jumps in returns separate from variance.
- Linear interpolation and Monte Carlo error in g_h; reported as the maximum relative MC standard error.
- One representative market; the empirical spread is only marginally above zero.

## Deviations

(none yet)
