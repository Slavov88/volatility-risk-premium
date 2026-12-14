# Test 11 results: the stressed-state tail pattern out of sample

Run `results/state11_20261214T163038Z` (seed 20261226, 1,999 draws, block 126). Design: PREREG11.md, no deviations.
All results OBSERVED.

## Verdict: NOT REPLICATED

| | Calm third | Middle | Stressed third | Spread (stressed − calm) |
|---|---|---|---|---|
| q95 of R/Q, 2017–2025 (cut points fixed before 2017) | 1.57 | 1.72 | 2.22 | +0.65 [−0.05, +3.78] |
| q90, 2017–2025 | 1.25 | 1.35 | 1.48 | +0.22 [−0.09, +0.81] |
| q95, pre-2017 (in sample) | 1.74 | 1.75 | 1.84 | +0.10 |

- The point estimate is large in 2017–2025 but its interval includes zero. Before 2017 the spread was small (+0.10).
  The pattern is concentrated in a few episodes and not reliable.
- **A state-dependent limit does not help:** separate fixed limits per state gave +0.4% [−0.3%, +1.2%] lower tail
  loss than one fixed limit. That is not significant.
- **The single fixed limit learned before 2017** (1.37× at the 90th, 1.78× at the 95th, all 10 series pooled)
  covered 86.2–92.3% at the 90th and 92.7–97.3% at the 95th across the 10 series in 2017–2025.
  In stressed states its 95% coverage fell to 92.6%; in calm states it rose to 96.9%.

## Consequence

Tests 9–11 agree: a constant multiplier is what rough-plus-jumps models predict, and the apparent state pattern does
not survive out of sample. The paper's rule stays one fixed number per quantile level. Stressed-state
under-coverage (92.6% at the 95th) should be stated as a known weakness.
