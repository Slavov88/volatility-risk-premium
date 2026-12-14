# Pilot 5: does pooling survive quantile-regression baselines?

Written 2026-12-13 after test 4 and before fitting any model below. Changes after the run go in
"Deviations"; this design text is not edited.

## Question

Pilot 2 showed that shrinking a short local ratio quantile toward a cross-market pool improves tail
forecasts. Its baseline, the empirical quantile of R/Q, ignores current market conditions beyond Q.
Two questions:
- **Q1.** Does SHRINK(12) still win against local quantile regressions that use implied variance and recent realized variance?
- **Q2.** Does pooling across markets also help when the forecasting model is a regression?

## Data

`data_build/features.csv.gz` from `build_features.py` (same public vintage as pilots 2–4). For market m, origin t:
y = R/Q (identical to the panel, max difference 7e-15), log Q, and log trailing realized variance over
5 sessions (RVw) and 22 sessions (RVm), from daily close-to-close returns ending at t.
The 1-session component is **not used**: with daily squared returns it is too noisy (270 exact zeros, and any
floor binds often). Targets: the nine ETFs of pilot 2. Pool: S&P 500 plus the other eight.

## Models (quantile regression of log R; forecast of R/Q = exp(fitted log R) / Q)

| Name | Regressors |
|---|---|
| QRIV | 1, log Q |
| HAR | 1, log RVw, log RVm (no options) |
| HARIV | 1, log Q, log RVw, log RVm |

Each fitted three ways:
- LOCAL(12) and LOCAL(60): the target's own origins in the last 12 or 60 months, all observations.
- POOL(12): the pool's origins in the last 60 months plus the target's own last 12 months, keeping every 5th origin per market by date (a speed measure; 30-day outcomes overlap heavily).

Training rows satisfy s + 30 days < fit date. **Refit monthly**, on the first test origin of each calendar month;
the coefficients apply to every origin in that month. Exact linear-programming solution (SciPy HiGHS).
A fit needs at least 60 rows, otherwise it is missing. Quantiles 0.50, 0.90, 0.95, fitted separately.

Also recomputed on the same dates, daily as in pilot 2: ratio LOCAL(12), LOCAL(60), SHRINK(12), POOL.
The asymmetry (daily ratio updates, monthly regression refits) favours the ratio methods slightly; it is recorded, not corrected.

## Evaluation

Test origins 2017–2025, on the common dates where every method exists; 2026 separately (secondary).
Pinball loss in implied-variance units; paired circular block bootstrap, block 126, 1,999 draws, seed 20261220; 95% intervals.

## Decision rules (fixed in advance)

- **Q1 survives** if SHRINK(12) beats **both** QRIV-LOCAL(12) and HARIV-LOCAL(12), with the 95% interval of the loss
  difference above zero, at **both** tau = 0.90 and 0.95, in **at least 5 of 9** targets.
- **Q2 survives** if HARIV-POOL(12) beats HARIV-LOCAL(12) on the same terms (both tails, at least 5 of 9).

Secondary, descriptive: QRIV and HAR pooled vs local; SHRINK(12) vs HARIV-POOL(12); at 60 months, QRIV-LOCAL(60) and
HARIV-LOCAL(60) vs ratio LOCAL(60) (is the paper's own rule beaten by a regression?); HAR vs HARIV (the value of options);
mean-loss ranking of all methods at L = 12.

## Known limitations

- Daily close-to-close realized variance, not intraday; HAR is weaker than in the intraday literature.
- Monthly refits and 5x thinning of the pool.
- Same correlated markets and one period as before.

## Deviations

1. The first run (`results/pilot5_20261213T213533Z`, left empty) crashed with a MemoryError: nine parallel workers with 2.2 GB free. `pilot5.py` gained a `--workers` option (default 3). Execution only; no design change, no result seen.
2. The second run (3 workers) failed the same way ("paging file is too small"; 2.7 GB of virtual memory free, used by other applications). Rerun with `--workers 2`. Execution only.
3. The third run (2 workers) failed the same way. `--workers 1` now runs in the main process; rerun with it. Execution only.
4. Runs 2 and 3 left empty directories `results/pilot5_20261213T213603Z` and `results/pilot5_20261213T213634Z`. The completed run is `results/pilot5_20261213T213657Z` (in-process, `--workers 1`).
