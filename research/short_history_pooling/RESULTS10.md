# Test 10 results: rough volatility plus variance jumps, with and without clustering

Run `results/sv10_20261214T160931Z` (seed 20261225; manifest.json holds the command, environment, configurations
and hashes). Design: PREREG10.md, no deviations. Simulation results are COMPUTATIONALLY OBSERVED (fixed seeds,
one run); explanations are CONJECTURED.

## Pre-registered verdict: JUMPS EXPLAIN, NOT CLUSTERING — but only just, and the strong reading fails

| | q90 | q95 | q95 calm third | q95 stressed third | Spread | Fit: sd log R / autocorr (target 0.819 / 0.608) |
|---|---|---|---|---|---|---|
| **Data** | 1.39 | **1.83** [1.61, 2.19] | 1.63 | 2.03 | **+0.40** [+0.02, +1.18] | |
| Test 9: rough, no jumps | 1.38 | 1.69 | 1.69 | 1.69 | −0.00 | 0.846 / 0.633 |
| C0 rough + Poisson jumps | 1.44 | **1.82** ✓ | 1.80 | 1.83 | +0.03 ✓ | 0.876 / 0.614 |
| C1 rough + Hawkes, clustering 0.5 | 1.33 | 1.64 ✓ | 1.63 | 1.64 | +0.01 ✗ | 0.815 / 0.633 |
| C2 rough + Hawkes, clustering 0.8 | 1.33 | 1.64 ✓ | 1.61 | 1.68 | +0.07 ✓ | 0.863 / 0.663 |
| C3 rough + Hawkes, larger jumps | 1.29 | 1.57 ✗ | 1.57 | 1.56 | −0.01 ✗ | 0.875 / 0.656 (unreliable, see below) |

✓ inside the empirical 95% interval. The rule's verdict follows because C0 is consistent on both features.

## What it shows

1. **Rough volatility plus occasional variance jumps reproduces the multiplier.** With Poisson jumps (about 4 a
   year, each multiplying variance by about 1.4 for a median jump and 2 on average and fading with a 10-session half-life), q95 = 1.82 against
   1.83 observed, and q90 = 1.44 against 1.39. Jumps add the missing tail mass left by the pure rough model (1.69).
2. **No tested mechanism produces a sizeable state pattern.** Every configuration gives a spread between −0.01
   and +0.07. The data's +0.40 is six times the largest. C0 and C2 are "consistent" only because the empirical
   interval's lower bound is +0.02. The verdict rests on that wide interval. It is not a reproduction of the pattern.
3. **Clustering does not help here.** With the same long-run jump rate, adding self-excitation lowered q95
   (1.82 → 1.64). The calibration then gave more of the variance dynamics to clustered jumps and less to the rough
   part. The spread rose only from +0.03 to +0.07.

## Reliability checks (diagnostic, after the run)

- **Monte Carlo error in the jump expectation g_h(λ):** the run reports the largest relative standard error over
  the grid. Typical states were checked separately (20,000 inner paths, h ≤ 21):
  - C0: 1.1–2.9%.
  - C2: 1.4–2.0% at λ ≤ 10, and 9.3% at λ = 40 (about the 99th percentile of λ).
  - C3: 51–76% at every λ. With mean jump size 0.8, e^J has infinite variance (it needs a mean below 0.5), so C3's
    implied variance is unreliable. **Discard C3.**
- **Calibration drift:** the final long simulations fit the targets less well than the short calibration runs
  (sd of log R 5–7% too high for C0, C2, C3; autocorrelation 9% too high for C2). The grid was coarse (4 × 8).

## Interpretation

- [COMPUTATIONALLY OBSERVED] A rough-volatility model with occasional upward variance jumps, calibrated only to
  the dispersion and persistence of realized variance, predicts 90% and 95% multipliers of about 1.44× and 1.82×
  implied variance. The data give 1.39× and 1.83×. This is a model-based account of why a near-constant multiplier
  of about 1.8 appears across markets.
- [CONJECTURED] The heavier tail in stressed states in the data is not explained by jumps or clustering as modelled.
  Remaining candidates: a risk premium that shrinks in stress (implied variance under-reacts), or the pattern
  being noise (its interval nearly touches zero, and test 7 found no forecasting gain from it).
- For the paper: the "why" section can say a rough-plus-jumps model reproduces the multiplier, and that the
  constant-in-state limit is what such models predict. Any state adjustment should wait for out-of-sample evidence.

## Limitations

- Jump parameters were hand-picked, not estimated; a different jump size or frequency would change q95.
- One representative market; no jumps in returns separate from variance.
- Coarse calibration grid and the drift noted above.
