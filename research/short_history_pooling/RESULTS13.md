# Tests 13 and 14 results: expected shortfall, and the multiplier across asset classes

Run `results/es13_20261214T163348Z` (seeds 20261228, 20261229; 1,999 draws, block 126). Design: PREREG13.md, no
deviations. All results OBSERVED, test period 2017–2025, 10 series.

Note on the constants: here the pooled training quantile uses every origin up to 2016-11-30 (q95 = 1.825).
Test 12's frozen value (1.785) came from test 11's sample, which drops each series' first 252 sessions.
Both are pre-2017 and out of sample for 2017 onward.

## Test 13: tail severity — PASS, with a large caveat

FZ0 joint VaR–ES score; positive D means the fixed rule is better.

| Fixed rule against | D | 95% interval |
|---|---|---|
| Rolling 60-month pool | +0.37 | [+0.14, +0.71] |
| Own 12 months | +0.74 | [+0.15, +1.56] |
| Own 60 months | +0.45 | [+0.19, +0.84] |

- The fixed pair (95% VaR 1.82×, expected shortfall 3.20× implied variance) scores better than every rolling
  alternative. For a short variance swap: a 1-in-20 month loses at least 0.82× the strike, and the average such
  month loses 2.2× the strike.
- **Every rule underestimates the severity.** Realized Y beyond the limit averaged 1.52× the forecast ES for the fixed
  rule (pool 1.52×, own 60 months 1.55×, own 12 months 2.06×). The 2017–2025 tail was much worse than any
  training window because of one episode. Origins from 15 January to 31 March 2020 are 278 of the 976
  exceedances and carry 60% of the total Y beyond the limit. Without them, the realized mean beyond the limit is
  2.74, below the forecast 3.20 (diagnostic, after the run). Exceedance rates were close to 5% for the fixed rule
  (4.9%) and the pool (5.3%), but 8.1% for own 12 months.

## Test 14: the same multiplier across asset classes — UNIVERSAL (not distinguishable)

Training (to 2016) multiples:

| Group | 90th | 95th |
|---|---|---|
| Equity (S&P 500, EWZ, EEM, EFA, FXI) | 1.33 | 1.85 |
| Commodity (GLD, SLV, USO, GDX) | 1.40 | 1.83 |
| Bond (TLT) | 1.40 | 1.74 |
| All | 1.37 | 1.82 |

- Pairwise differences at the 95th: equity − commodity +0.01 [−0.44, +0.96], equity − bond +0.11 [−0.26, +0.70],
  commodity − bond +0.10 [−0.55, +0.51]. None significant, but the intervals are wide. "Not distinguishable" is
  not "equal".
- Using another group's multiple on 2017–2025 changes tail loss by −1.0% to +0.1%. No change is significant; the
  largest are borrowing the equity or commodity multiple for TLT (−0.6% and −1.0%, intervals just touching zero).
- 95% coverage of the all-markets multiple in 2017–2025: equity 94.8%, commodity 94.8%, bond 97.5%.

## Consequence

The 95% multiple is about 1.8× implied variance for equities, commodities and bonds alike, as far as these 10
U.S.-listed series can tell. The fixed rule's VaR is well calibrated, but its expected shortfall needs a stress
add-on: the 2017–2025 shortfall was 50% larger than forecast, almost entirely because of early 2020.
