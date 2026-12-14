# Pilot 2: short-history pooling across ETF volatility indices, without U.S. equity duplicates

Written 2026-12-13, after pilot 1 (`results/run_20261213T210449Z`, see RESULTS.md) and after building and
validating the ETF panel, but before computing any pilot-2 forecast or loss. Changes after the run go in
"Deviations"; this design text is not edited.

## Why a second pilot

Pilot 1 passed with 4 of 6 markets, but 3 of the 4 were U.S. equity indices nearly identical to the
S&P 500 that sits in every pool. Pilot 2 removes them and uses markets that differ from the S&P 500.

## Data

Fresh public download on 2026-12-13 by `paper/transfer/replication/public_markets.py` (Cboe index closes,
Yahoo Finance unadjusted ETF closes), ratios built by `build_panel.py` with the repository's
`market_tests.market_ratios`. Panel validation: for all nine targets, the paper's five-year median rule on
this panel reproduces `market_screen.json` exactly (dates, U.S. hits, local hits).

- Targets (9): EWZ, EEM, EFA, FXI, GDX, GLD, USO, SLV, TLT.
- Excluded: XLE (VXXLE) and FXE (EVZ), which could not be downloaded (Cboe 403, FRED refused);
  SMH (VXSMH starts September 2025, no test-period history). No U.S. equity index is a target or in any pool
  other than the S&P 500 itself.
- Pool for target m: S&P 500 plus the other eight targets.
- FXI, GDX and SLV have no index closes between early 2022 and September 2025; their test samples are shorter.

## Forecasts and evaluation

Identical to PREREG.md (LOCAL(L), SPX, POOL, SHRINK(L) with n0 = 12; quantiles 0.50, 0.90, 0.95;
L in {6, 12, 24, 36, 60}; 60-month borrowed window; pinball loss in implied-variance units; test origins
2017–2025, 2026 separately; paired circular block bootstrap, block 126, 1,999 draws, seed 20261213),
with two changes:

- No option-free baseline (it needs the archived trailing-variance file, which exists only for EWZ).
- One added **secondary** method, SHAPE(L), testing pilot 1's observation that U.S. calibration fails at the
  centre but not the tail: q_tau = q_LOCAL(L),0.5 x (q_POOL,tau / q_POOL,0.5). The centre is local and the
  tail shape is borrowed. At tau = 0.5 it equals LOCAL(L).

Known approximation: SHRINK's n counts 30-day spans from the first observation in the window, so for FXI,
GDX and SLV a window spanning their 2022–2025 data gap overstates n. This affects only windows longer than
the gap allows and is recorded, not corrected, to keep the method identical to pilot 1.

## Kill criterion (fixed in advance)

At L = 12 months, the direction **survives** only if SHRINK has D > 0 with the 95% interval excluding zero
at **both** tau = 0.90 and tau = 0.95 in **at least 5 of the 9** targets. Otherwise it is killed.

Secondary, descriptive, no pass/fail: (a) SHAPE vs LOCAL and vs SHRINK; (b) S&P-calibrated coverage at the
median and in the tail for each target, to test whether "fails at the centre, not in the tail" generalizes.

## Deviations

1. `pilot2.py` skips any sample with fewer than 252 dates, so the pre-registered 2026 later sample (216 dates) was not evaluated in `results/pilot2_20261213T211357Z`. It was computed afterwards from the saved forecasts as `exploratory_2026.csv` (seed 20261215). It is labelled exploratory because it was run after seeing the main result.
2. After the run, two exploratory comparisons were made from `cells.csv`: S&P-calibrated forecasts against LOCAL(60), and LOCAL(60) coverage. They do not change the verdict.
3. Also exploratory: paired comparisons of SHAPE(12), POOL and SPX against SHRINK(12) at the 90th and 95th percentiles (`exploratory_method_pairs.csv`, seed 20261216).
