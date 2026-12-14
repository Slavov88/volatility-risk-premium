# Test 12 results: the frozen fixed limit on three holdouts

Run `results/holdout12_20261214T163213Z` (seed 20261227, 1,999 draws, block 63). Design: PREREG12.md, no deviations.
Frozen rule: limit = 1.371× (90%) or 1.785× (95%) current implied variance. All results OBSERVED.

## Verdict: PASS (95% level), with clear drift at the 90% level

| Holdout | 95% coverage (daily / nonoverlapping) | Kupiec p, 95% | 90% coverage | Kupiec p, 90% | Loss vs POOL | Loss vs own history |
|---|---|---|---|---|---|---|
| H1: 2026, 10 series | 92.6% / 92.7% (110 windows) | 0.30 | **83.9%** | **0.04** (too many breaches) | +3.0% [−5.5, +5.5] | **−11.2%** [−18.5, −2.0] (own 12 months better) |
| H2: SMH, new market | 91.4% / 92.9% (14 windows) | 0.73 | 85.2% | 0.61 | +1.1% [−18.9, +4.4] | +14.8% [−41.1, +38.3] (own expanding history) |
| H3: S&P 500, 1990–2004 | 98.5% / 97.8% (180 windows) | 0.056 | **95.8%** | **<0.001** (too few breaches) | — | −13.6% [−36.0, +3.0] (own 60 months) |

Positive loss numbers mean the fixed limit is better.

## Reading

- **The 95% limit held on all three holdouts.** It held in a year it never saw, in a market that did not exist when
  it was set, and in a decade and a half before its training data. Coverage ranged from 91.4% to 98.5%. No Kupiec
  rejection at 5%, though 1990–2004 came close (p = 0.056, too conservative).
- **The 90% limit drifts with the era.** It was too tight in 2026 (83.9% coverage, rejected) and too loose in
  1990–2004 (95.8%, rejected). The S&P 500's tail was thinner in the 1990s (test 4's dispersion 0.87 in log terms
  then, against 1.42 in 2017–2025).
- **The new market (SMH):** SMH's own expanding history covered only 78.7% at the 95% level. The fixed limit
  covered 91.4% and the pool 89.3%. With 14 independent windows the loss comparison is not significant.
- **2026 is a counterexample to "borrowing beats local history":** in 2026, each series' own 12 months beat the
  fixed limit by 11% in tail loss, significantly. This matches pilot 2's mixed 2026 results.

## Consequence for the claim

The defensible claim is about the 95% level: a single cross-market multiple of about 1.8× implied variance gave
91–99% coverage across 1990–2026 and in a brand-new market. Two things are not supported: a universal constant at
every level, and the claim that it always beats local history. The 90% multiple moves with the era.
