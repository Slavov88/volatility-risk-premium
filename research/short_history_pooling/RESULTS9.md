# Test 9 results: what standard volatility models predict for the tail of R/Q

Run `results/sv9_20261214T154830Z` (seed 20261224; manifest.json holds the command, environment, grids and
hashes). Design: PREREG9.md. Two earlier attempts stopped before writing results. Both folders are kept and
recorded as Deviations 1–2. The simulations are seeded, so all three runs simulate the same paths.

Status: model results are COMPUTATIONALLY OBSERVED (simulation with fixed seeds, single run). Empirical
numbers are OBSERVED. Explanations below are CONJECTURED.

## Calibration (persistence and vol-of-vol matched to the data)

| Model | Parameters chosen | sd log R (target 0.819) | 21-session autocorr (target 0.608) | Q / E^P[R] for median Y = 0.674 |
|---|---|---|---|---|
| M1 Heston, proportional premium | κ = 5/yr, ξ/√θ = 2.5 | 0.852 | 0.596 | 1.32 |
| M2 Heston, standard λv premium | same | 0.852 | 0.596 | not reachable (see below) |
| M3 log-normal OU | α = 5/yr, sd log v = 0.8 | 0.816 | 0.632 | 1.31 |
| M4 rough log-vol (H = 0.1) | damping 1/yr, sd log v = 0.9 | 0.846 | 0.633 | 1.27 |

All four fit the two targets within about 4%. With proportional premiums, implied variance must be about 27–32% above
the model's physical expectation to give the observed median.

## Predictions against the data

| | q90 | q95 | q95, calm third | q95, stressed third | Spread (stressed − calm) |
|---|---|---|---|---|---|
| **Data** (10 series, 2005–2025) | 1.385 | **1.83** [1.61, 2.19] | 1.63 | 2.03 | **+0.40** [+0.02, +1.18] |
| M1 Heston, proportional | 1.27 | 1.52 ✗ | 1.66 | 1.41 | −0.25 ✗ |
| M2 Heston, λv (median 0.742, unmatched) | 1.41 | 1.68 ✓ | 1.85 | 1.54 | −0.31 ✗ |
| M3 log-normal OU | 1.28 | 1.53 ✗ | 1.56 | 1.52 | −0.04 ✗ |
| M4 rough log-vol | 1.38 | **1.69 ✓** | 1.69 | 1.69 | −0.00 ✗ |

"Calm" and "stressed" are the lowest and highest thirds of x: implied variance relative to its own median over the
past year. ✓ means inside the empirical 95% interval.

## What the comparison shows

1. **Only the rough model reproduces the size of the tail.** With the same persistence and dispersion of
   realized variance, the rough model's 95th percentile is 1.69, inside the data's interval, with q90 = 1.38
   (data 1.385). Heston and the classic log-normal model give 1.52–1.53, too thin. Long-memory (rough) volatility
   is therefore a candidate explanation for why the multiplier is about 1.8 (CONJECTURED).
2. **No model gets the state pattern right.** In the data the tail is heavier when implied variance is high
   relative to its recent level (+0.40). Heston predicts the opposite (−0.25 to −0.31): its vol-of-vol scales
   with √v, so calm states have relatively wilder variance. The log-normal and rough models predict no pattern.
   The empirical spread is only marginally above zero (interval [+0.02, +1.18]). Test 7 found that conditioning on
   this state did not improve forecasts. Treat the pattern as weak.
3. **Heston's standard risk premium is too small.** With the dynamics calibrated to the data, the usual λv form
   (κ*θ* = κθ) cannot push the median ratio below 0.742, against 0.674 observed, even at θ*/θ = 100. The
   premium in this form is bounded. This is a known limitation of affine premia, not a new result, but it shows
   plain Heston cannot fit both the dynamics and the premium here.
4. **What is missing from all four models** (CONJECTURED): something that makes realized variance blow up more
   when volatility is already elevated, such as self-exciting jumps (Hawkes-type, as in the rough Hawkes–Heston
   literature), or a premium that shrinks in stress so that Q under-reacts. Either could produce the positive
   spread. Neither was tested.

## Implications for the paper

- The fixed multiplier (about 1.4× at the 90th, 1.8× at the 95th) is what a rough-volatility world calibrated to
  these markets would produce. A single-parameter-family explanation is available.
- A constant multiplier is also what scale-invariant (log-normal, rough) models predict. Heston predicts it should
  vary with the volatility state, the wrong way. This gives a model-based reason to prefer a constant over a
  state-dependent limit, and a reason not to use Heston for these limits.
- The positive state spread, if it survives E4 and the 2026–2027 holdout, would argue for a modest add-on to the
  limit in stressed states, and for jump clustering in the model.

## Limitations

- No jumps in any model; one representative market rather than ten.
- Two calibration moments only; grids are coarse (9 × 9 or 7 × 9).
- Rough kernel discretised daily, truncated at 2,000 days.
- The empirical intervals treat the ten series as one pooled sample on a shared calendar; terciles use full-sample
  cut points per series (descriptive).
