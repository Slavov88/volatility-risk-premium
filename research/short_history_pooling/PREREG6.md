# Test 6: choose the shrinkage weight on pre-2017 data, then evaluate 2017–2025 once

Written 2026-12-14 after pilot 5 (`results/pilot5_20261213T213657Z`, RESULTS5.md) and before computing any
statistic below. Changes after the run go in "Deviations"; this design text is not edited.

## Hypothesis (CONJECTURED)

A blend of the target's own short history and the cross-market pool, with the blend weight chosen only on
pre-2017 data, forecasts 2017–2025 tail quantiles of R/Q better than **both** endpoints: the target's own
12 months alone (LOCAL12) and the pool alone (POOL).

Mechanism: one year of local data is too noisy for a tail quantile; the pool has the wrong level for a given
market (the centre gap of tests 3 and 4). A blend trades the two errors off. Pilot 5 suggests the fixed weight
n0 = 12 trusts local data too much in the tail.

Strongest baselines: POOL (best tail method in pilot 5, relative loss 1.020 at the 95th) and LOCAL12.
Also reported: the old fixed rule SHRINK n0 = 12, and LOCAL60 (five years of own history).

## Data

`data_build/etf_panel.csv.gz`, the same vintage as pilots 2 and 5. Targets: EWZ, EEM, EFA, FXI, GDX, GLD, USO,
SLV, TLT. Pool for target m: S&P 500 plus the other eight targets, 60-month window (as pilot 2).

## Forecast family

For local window L months, with q_loc = local empirical quantile, q_pool = pooled empirical quantile,
n = months of matured local history in the window (as pilot 2):

    SHRINK(L, n0): log q = w log q_loc + (1 − w) log q_pool,  w = n / (n + n0).

n0 = 0 is LOCAL(L); n0 = ∞ is POOL. Grid: n0 ∈ {0, 1, 2, 3, 6, 12, 24, 48, 96, 192, ∞}.
Windows, maturity rule, MIN_OBS = 20 and quantile levels are unchanged from pilot.py.

## Tuning (pre-2017 only)

- Tuning origins: from each target's first origin with a defined forecast through **2016-11-30**. The gap of
  one month keeps every tuning outcome (30-day realized variance) matured before the first test origin.
- L ∈ {6, 12, 24, 36}. Only origins where LOCAL(L) and POOL are both defined.
- Objective for quantile level tau: mean over (target, L) of [mean pinball loss of SHRINK(L, n0)] / [mean
  pinball loss of POOL] on that target's tuning origins. Targets with fewer than 252 tuning origins for a given
  L are dropped from that L.
- **Two weights are chosen:** n0_med for tau = 0.50, and n0_tail by the average of the objective over
  tau = 0.90 and 0.95. The chosen values are argmin over the grid; ties go to the larger n0.
- Reported, not used: the full objective curve, and leave-one-target-out choices (stability).

## Holdout (2017–2025, evaluated once)

TUNED(L) = SHRINK(L, n0_tail) for tau ∈ {0.90, 0.95}, SHRINK(L, n0_med) for tau = 0.50.

**Primary statistic**, L = 12, tau ∈ {0.90, 0.95}: for comparator X ∈ {POOL, LOCAL12},

    G_X = mean over 9 targets and both tail levels of [1 − loss(TUNED12) / loss(X)],

losses summed over each target's 2017–2025 origins where all methods are defined.

**Joint uncertainty:** one circular block bootstrap on the shared calendar of all 2017–2025 origins in the
panel (block 126 sessions, 1,999 draws, seed 20261221). The same resampled calendar positions are used for
every target, so cross-market dependence carries into G_X. A target's losses enter only on resampled dates
where it has a forecast. 95% percentile intervals.

## Decision rule (fixed in advance)

- SUPPORTED if the 95% intervals of both G_POOL and G_LOCAL12 lie above zero.
- POOL SUFFICES if the interval of G_POOL contains zero or lies below it and G_LOCAL12 lies above zero.
- CONTRADICTED if the interval of G_LOCAL12 lies below zero.
- INCONCLUSIVE otherwise.
- If the tuning picks n0_tail = ∞ (pure pool) or 0 (pure local), TUNED equals an endpoint; the verdict is then
  ENDPOINT SELECTED and the holdout reports that endpoint against the other.

## Secondary (reported, no pass/fail)

- Same statistic for L ∈ {6, 24, 36}, per tail level, and per target (with per-target bootstrap intervals).
- TUNED12 against SHRINK(12, 12) and against LOCAL60.
- The median: TUNED12 (n0_med) against POOL and LOCAL12.
- Oracle n0 on 2017–2025 (the argmin of the same objective on the holdout), only to show how far the
  pre-2017 choice is from the best possible fixed weight. It is not a forecast.
- Coverage of TUNED12 at each level.

## Known limitations

- Pre-2017 tuning covers 2012–2016 for most targets (indices start March 2011); EFA, GLD, USO and TLT have more.
- Test 4 found the S&P 500's tail spread is rising over time, so a weight tuned on 2012–2016 may be stale.
- FXI, GDX and SLV have no index closes from early 2022 to September 2025.
- The 2017–2025 sample has already been looked at in pilots 2 and 5 (for other methods). Only the tuning of
  n0 is new and out of sample; the comparison is not a pristine holdout of the whole research programme.
- Nine targets share the S&P 500 in every pool and are correlated; the joint bootstrap accounts for this only
  through shared calendar blocks.

## Deviations

(none yet)
