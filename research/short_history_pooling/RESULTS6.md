# Test 6 results: shrinkage weight tuned before 2017, evaluated on 2017–2025

Run `results/tune6_20261214T012050Z` (seed 20261221, 1,999 draws, block 126; manifest.json holds the
command, environment, input hashes and tuning counts). Design: PREREG6.md, written before the run. No deviations.
Runtime 2 min 12 s, single process.

## Verdict: POOL SUFFICES (OBSERVED)

The weight chosen on pre-2017 data beats the target's own 12 months clearly but is indistinguishable from the
pure pool. The hypothesis that a tuned blend beats **both** endpoints is not supported.

| Primary, L = 12, tau ∈ {0.90, 0.95} | G (mean loss reduction) | 95% joint interval |
|---|---|---|
| TUNED12 vs POOL | −0.1% | [−2.0%, +1.0%] |
| TUNED12 vs LOCAL12 | +12.2% | [+1.9%, +31.8%] |

## Tuning (pre-2017 origins, through 2016-11-30)

1,398–2,951 tuning origins per target (36 target–L cells for the median, 72 for the tails). Objective = loss
relative to POOL (below 1 is better than the pool).

| n0 | 0 (local) | 3 | 6 | 12 | 24 | 48 | 96 | 192 | ∞ (pool) |
|---|---|---|---|---|---|---|---|---|---|
| Median | 1.001 | 0.980 | **0.976** | 0.977 | 0.981 | 0.986 | 0.991 | 0.995 | 1.000 |
| Tails | 1.168 | 1.069 | 1.039 | 1.016 | 1.003 | 0.998 | **0.997** | 0.998 | 1.000 |

- Chosen: **n0_med = 6, n0_tail = 96**. With 12 months of local data, the tail weight on local history is
  12/108 = 11%; at the median it is 12/18 = 67%.
- Stable: leaving out one target at a time gives n0_tail = 96 in 7 of 9 cases (48 without EWZ, 192 without GDX)
  and n0_med = 6 in 7 of 9 (12 without GDX or TLT).
- The tail curve is flat from n0 = 48 to ∞ (within 0.3%): before 2017 the pool alone was already nearly optimal.
- The old fixed weight n0 = 12 was 1.6% worse than the pool in the tail before 2017; it was never the best choice.

## Holdout (2017–2025, evaluated once)

TUNED(L) against each comparator, mean over 9 targets; joint 95% intervals.

| L | vs POOL, tails | vs LOCAL(L), tails | vs SHRINK n0=12, tails | vs POOL, median | vs LOCAL(L), median |
|---|---|---|---|---|---|
| 6 | −0.0% [−0.4, +0.8] | **+20.7%** [+8.7, +40.3] | +1.5% [−1.9, +5.0] | −0.5% [−1.6, +0.5] | **+4.1%** [+2.7, +7.1] |
| 12 | −0.1% [−2.0, +1.0] | **+12.2%** [+1.9, +31.8] | +2.5% [−1.2, +11.1] | −0.5% [−1.8, +0.6] | **+1.9%** [+1.0, +4.3] |
| 24 | −0.4% [−2.0, +0.4] | **+5.0%** [+1.7, +12.7] | **+2.1%** [+0.4, +6.4] | **−0.8%** [−2.6, −0.0] | **+1.1%** [+0.4, +3.3] |
| 36 | −0.1% [−1.0, +1.0] | **+2.3%** [+0.9, +5.8] | **+1.1%** [+0.2, +3.1] | −0.8% [−3.2, +0.2] | **+0.9%** [+0.2, +3.0] |

Bold: interval excludes zero.

- **Against five years of own history (LOCAL60), L = 12:** tails +0.6% [−2.3, +3.1], median −0.1% [−1.4, +2.1].
  A target with one year of history, using the tuned blend, forecasts as well as one with five years.
- **Against the old rule SHRINK(12, 12):** better in the tails at every L (significant at L = 24, 36), but
  slightly and significantly worse at the median at every L (−0.3% to −0.5%). The median weight n0 = 6 trusts
  local data too much.
- **Per target, L = 12:** against LOCAL12 at the 95th percentile, 6 of 9 intervals exclude zero (all but GLD, SLV
  and TLT); against POOL, no target's interval excludes zero at either tail level.
- **Coverage, L = 12, 2017–2025:** TUNED 50.5% / 89.9% / 94.8% at the 50th/90th/95th (POOL 50.1 / 89.8 / 94.8;
  LOCAL12 50.4 / 87.1 / 91.8; LOCAL60 52.4 / 89.5 / 94.0).

## Oracle check (not a forecast)

The best fixed n0 for L = 12 on 2017–2025 itself: **tails ∞** (pure pool; the curve is monotone, 96 is within
0.1%), **median 48** (n0 = 6 is 0.6% worse). The pre-2017 tail choice was close to the best possible; the median
choice was not. The median optimum moving from 6 to 48 means local information about the centre was worth less
after 2017 than before, despite the centre gap of tests 3 and 4.

## Interpretation (separated by status)

- OBSERVED: For tail quantiles of R/Q, the information in a target's own 1–3 years of data adds nothing
  measurable to a 60-month cross-market pool. The usable rule is "use the pool in the tail".
- OBSERVED: Short local history alone is clearly harmful in the tail: the pooled blend cuts tail loss by 12–21% relative
  to local-only forecasts at L = 6–12.
- OBSERVED: Pooled tails are well calibrated on 2017–2025 (94.8% at the 95th).
- CONJECTURED: The centre gap (ETF medians above the S&P's) is real but small relative to the noise in one year of
  local data, so the pool's level error costs less than the local estimate's variance. Not tested directly.
- Not established: anything about 2026 onward; the tuned weights rest on 2012–2016 for most targets.

## What this changes

The pilot 2 claim ("SHRINK with n0 = 12 beats local history in the tail") stands, but the shrinkage is not what
does the work: the pool alone does as well. A paper framed on pooling should present the plain pool as the rule
and the blend only as a robustness check.
