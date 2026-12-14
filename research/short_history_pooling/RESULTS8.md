# Test 8 results: is the fixed tail multiplier stable across periods?

Reported run: `results/stab8_20261214T152735Z` (seed 20261223, 1,999 draws, block 126; manifest.json holds the
command, environment and input hashes). Design: PREREG8.md, written before the run. Runtime under 1 minute.
An earlier run, `results/stab8_20261214T152631Z`, is kept unchanged. It is identical except that its P0 intervals
are NaN because of a bug (Deviation 1).

All results are OBSERVED. Nothing here is proved.

## Verdict: MIXED

- The fixed multiplier was **never significantly worse than the rolling pool out of sample**, in any of the three
  periods.
- **The 10% criterion failed.** The 95th-percentile constant learned on 2005–2010 (2.02× implied variance) is
  14% above the one learned on 2011–2016 (1.77×), more than the 10% the rule allows.

| Pre-registered check (P2 = 2017–2025) | Result |
|---|---|
| CONST_A (learned 2005–2010) vs POOL, tails | +1.0% [−2.7, +2.9] |
| CONST_B (learned 2011–2016) vs POOL, tails | +1.4% [−0.1, +5.7] |
| Either constant worse than POOL by more than 2% with interval below zero? | No → not UNSTABLE |
| \|c_A − c_B\| / c_B at the 95th, all ten series | 14.0% (bootstrap interval −28% to +124%) → not STABLE |

## The constants (pooled over the S&P 500 and the nine ETFs)

| Learned on | Observations | 50th | 90th | 95th |
|---|---|---|---|---|
| 2005–2010 (A) | 4,311 | 0.699 | 1.390 [1.16, 2.14] | 2.021 [1.38, 3.79] |
| 2011–2016 (B) | 14,640 | 0.691 | 1.371 [1.21, 1.57] | 1.773 [1.48, 2.24] |
| 2005–2016 (A+B, test 7's CONST) | 19,061 | 0.692 | 1.373 | 1.825 |

Intervals are 95% block-bootstrap intervals over each training period's calendar. They use an inverted empirical
CDF with the resampled date counts as weights; the point values use NumPy's linear interpolation (the two differ
by at most 0.004).

- **The median and 90th percentile are stable:** they differ by 1.1% and 1.4%.
- **The 95th percentile is not pinned down.** A has few markets and includes 2008: S&P 500 1,489 observations, TLT 1,481,
  EFA 735, GLD and USO 303 each, and none for the other five ETFs. Its 95% interval runs from 1.38 to 3.79, so the 14% gap is well inside the noise.

## Out-of-sample accuracy against the rolling pool

Tail loss reduction (90th and 95th averaged), mean over targets, joint 95% intervals. Positive means the constant
is better.

| Scoring period | Constant (out of sample) | vs POOL | vs LOCAL12 |
|---|---|---|---|
| P0: 2006–2010, backward (TLT, EFA, GLD, USO) | B | **+12.3%** [+7.0, +18.1] | +9.7% [−20.3, +28.7] |
| P1: 2011–2016, forward (9 ETFs) | A | +2.2% [−3.0, +6.9] | **+18.3%** [+6.5, +25.7] |
| P2: 2017–2025 (9 ETFs) | A | +1.0% [−2.7, +2.9] | **+13.2%** [+2.0, +34.1] |
| P2: 2017–2025 | B | +1.4% [−0.1, +5.7] | **+13.5%** [+2.5, +35.9] |
| P2: 2017–2025 | A+B | **+1.4%** [+0.1, +5.3] | **+13.5%** [+2.6, +35.6] |

Bold: interval excludes zero. P0 drops 42 of 1,999 draws in which a short-history target (GLD, USO, from November
2009) had no resampled date.

- **The level difference barely matters for accuracy.** On 2017–2025, A against B is −0.4% [−5.9, +1.2]. The
  pinball loss is flat around the 95th percentile.
- **Per target, 2017–2025:** constant A is at least as good as POOL in 8 of 9 ETFs (TLT −1.1%); B in 8 of 9 (FXI −0.6%).
- **The 2008 crisis (P0)** is where the constant helps most. The rolling pool lags: it set limits too low going
  into the crisis and too high after it. For TLT its 95% limit averaged 1.44× in 2007 (82% coverage) and 3.08× in
  2009 (100% coverage). For EFA it covered 77% in 2008 and 100% in 2009. The constant (about 1.8×) did 12%
  better. The constant was
  learned after the fact, so this is only a consistency check, not a forecast that could have been made in 2008.
- **Coverage stays close to nominal in every period.** At the 95th percentile: constant B 94.8% (P0), 94.9% (P1),
  94.9% (P2); POOL 95.4%, 95.5%, 94.8%; LOCAL12 89.1%, 90.8%, 91.8%.

## A counterexample to an earlier description

The S&P 500's own log(q95/q50) of R/Q is:

| 2005–2010 | 2011–2016 | 2017–2025 |
|---|---|---|
| 1.25 | 1.02 | 1.42 |

Test 4 reported a rise in every period since 1990 (0.87, 0.95, 1.17, 1.42 for 1990–1999, 2000–2007, 2008–2016,
2017–2025). With these cut points the spread falls first and then rises. The "steady widening" description
depends on where the periods are cut: 2008 sits in a different block. STATUS.md is corrected. What survives is
that 2017–2025 has the widest S&P tail of any period examined.

## Interpretation (status in brackets)

1. [OBSERVED] A fixed multiple of implied variance gives tail limits at least as accurate as a rolling 60-month
   pool in three non-overlapping periods. It is far more accurate than one year of local history (13–18%).
2. [OBSERVED] The 90th-percentile multiple is pinned down (about 1.37–1.39×). The 95th is not: 1.77× to 2.02×
   depending on the training period, with wide intervals. This is too imprecise to call a universal constant.
3. [CONJECTURED] A usable rule: a 90% limit at about 1.4× implied variance; a 95% limit of about 1.8–2.0× from
   the longest available pooled history, with the 95th treated as uncertain within that range. Untested beyond
   these nine ETFs and the S&P 500.
4. Not established: whether the constant holds outside U.S.-listed products (E4) or after 2025 (E6).

## Deviations

See PREREG8.md, Deviation 1: after the first run, the bootstrap was changed to drop draws in which a target had
no resampled scored date (0/0). This affected only P0 intervals; all point estimates and every P1 and P2 number
are identical in both runs.
