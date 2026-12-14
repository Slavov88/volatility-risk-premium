# Status: cross-market calibration of realized/implied variance (research/short_history_pooling)

Last updated 2026-12-14 (after tests 11–14; see FINDINGS.md for the publishable summary). Branch `research/short-history-pilot`, from `dev` at `a3d92ad`. Nothing committed yet.

## Current frontier

The paper's central result generalizes: ETF realized/implied ratios are higher than the S&P 500's at the
centre, in 9 ETFs and in a pre-2017 holdout. Pooling across markets helps tail forecasts when local history is
short; for the tail, the plain 60-month pool is as good as any tuned blend (test 6), and in 2017–2025 a fixed
cross-market multiple of implied variance (about 1.4× at the 90th, 1.8× at the 95th) did as well or slightly better (test 7). After tests 11–14 the frontier is a publishable claim (FINDINGS.md): one cross-asset
95% multiple of about 1.8× implied variance holds out of sample in 2017–2026, in a 2025-launched market and in 1990–2004, is the same
across asset classes as far as the data can tell, and is reproduced by a rough-volatility-plus-jumps model. Test 15 then confirmed it in five non-U.S.
equity markets; crypto is outside the rule.

## Confirmed results (all OBSERVED; nothing here is proved)

| Result | Evidence |
|---|---|
| Paper's numbers reproduce from released files (one exception: the 165/57 extreme counts) | Audit, plus the 999-draw refit matching the committed intervals exactly |
| Centre gap: ETF median R/Q above the S&P 500's | Test 3: significant 9/9 (2017–2025); test 4: joint +0.24 [+0.15, +0.35] in the pre-2017 holdout |
| Pooling short local histories improves tail quantile forecasts; the benefit is gone by about 3 years | Pilot 1 (4/6, mostly U.S. duplicates); pilot 2 (6/9 ETFs, pre-registered pass) |
| The tail gains are insurance-like | SHRINK wins on 32–54% of days and gains from avoiding large misses |
| S&P 500 tail-to-median spread of R/Q is widest in 2017–2025 (1.42). Test 4's cuts showed a rise in every period since 1990 (0.87 → 1.42); with 2005–2010 / 2011–2016 cuts it falls first (1.25 → 1.02 → 1.42), so "steady widening" depends on the cut points | Tests 4 and 8, descriptive |
| Pooled forecasts with 12 months of local data match the best method tested, including five years of local history and HAR/quantile-regression baselines | Pilot 5 (secondary comparisons; the pre-registered passes were uninformative) |
| The paper's simple ratio rule is not beaten by HAR or quantile regressions on daily data; options carry most of the information | Pilot 5 |
| Launch study: for a market with 3–12 months of history, borrowing beats its own history in 9/9 ETFs (11–16% lower tail loss) | Test 7 E1, pre-registered PASS |
| Short variance-swap backtest: pooled 95% limit fails coverage tests in 1/9 ETFs; one-year local limits breach risk budgets 7.4% of the time; 95% limits do not bound March 2020 losses (4.7–21 budgets) | Test 7 E2, pre-registered PASS |
| A fixed pooled multiple of implied variance is never significantly worse than the rolling pool out of sample in 2006–2010, 2011–2016 or 2017–2025, and is 12% better through 2008. The 90th multiple is stable (1.37–1.39×); the 95th is not pinned down (2.02× from 2005–2010, 1.77× from 2011–2016, interval of the gap −28% to +124%) | Test 8, pre-registered verdict MIXED |
| EVT tails and volatility-regime conditioning do not beat the plain pool; a fixed pre-2017 multiplier beats it slightly at the 95th (+2.1% [+0.3, +7.2]) | Test 7 E3, pre-registered MIXED |
| Model check: calibrated to the same realized-variance dynamics, a rough log-volatility model gives q95(R/Q) = 1.69 (data 1.83 [1.61, 2.19]); Heston and log-normal OU give 1.52–1.53. No model reproduces the data's heavier tail in high-vol states (+0.40 [+0.02, +1.18]); Heston predicts the opposite sign. Heston's standard λv premium cannot reach the observed median ratio | Test 9, simulation (COMPUTATIONALLY OBSERVED) |
| Rough volatility plus occasional upward variance jumps (calibrated to realized-variance dispersion and persistence only) gives multipliers of 1.44× (90th) and 1.82× (95th) vs 1.39× and 1.83× in the data; no jump or clustering configuration produces the data's heavier tail in stressed states (model spreads −0.01 to +0.07 vs +0.40) | Test 10, simulation; pre-registered verdict JUMPS EXPLAIN, NOT CLUSTERING (on a wide interval) |
| Stressed-state tail pattern does not replicate out of sample; state-dependent limits do not help (+0.4% [−0.3, +1.2]) | Test 11, NOT REPLICATED |
| Frozen fixed limit (1.371× / 1.785×) holds at 95% on 2026 (92.6%), SMH launched 2025 (91.4%) and S&P 500 1990–2004 (98.5%); 90% level drifts (83.9% in 2026, 95.8% in 1990–2004); own 12 months beat it in 2026 (−11.2%) | Test 12, PASS at 95% |
| Fixed VaR+ES beats rolling pool and own history on the FZ0 score; realized ES 1.52× forecast, 60% of excess from early 2020 | Test 13, PASS |
| 95% multiple not distinguishable across equity (1.85), commodity (1.83) and bond (1.74); cross-use changes loss ≤ 1% | Test 14, UNIVERSAL (low power) |
| Frozen U.S.-learned multiplier holds in 5 non-U.S. equity markets (VSTOXX, VDAX-NEW, India VIX, ASX VIX, Nikkei VI): 0/5 Kupiec rejections, pooled 95% exceedance 5.2% over 997 windows; beats own history in each market's first 2 years; fails for ETH | Test 15 (E4), equity GENERAL, crypto NOT GENERAL |
| Tail weight tuned before 2017 (n0 = 96) beats local 12 months on 2017–2025 (+12.2% [+1.9, +31.8]) but ties the pure pool (−0.1% [−2.0, +1.0]); pooled tails cover 94.8% at the 95th | Test 6, pre-registered verdict POOL SUFFICES |

## Failed or retired directions

- "S&P history gets the ETF tail right": test 3 inconclusive (no power); test 4 shows it fails before 2017.
- "S&P tail thresholds are conservative for ETFs": holds on average in 2017–2025 only.
- SHAPE (local centre, borrowed tail shape): not distinguishable from simpler rules.
- Local quantile regressions on 12 months of data: badly overfitted; worse than the plain ratio quantile.
- Shrinkage as the mechanism: the blend adds nothing over the plain pool in the tail (test 6); n0 = 12 was never optimal.
- EVT (generalised Pareto) tails, local or pooled: worse than the empirical pool (test 7).
- Heston (square-root) dynamics as a model for R/Q tails: tail too thin and state pattern of the wrong sign (test 9).
- Self-exciting (Hawkes) variance jumps as the source of the stressed-state tail: no gain over Poisson jumps (test 10).
- Equivalence testing at ±10% with this sample: no power (half-width 0.39 at the 95th percentile).

## Unresolved bottlenecks

- Tail evidence rests on about 9 S&P shock episodes per decade.
- The 2026 later sample does not confirm the pooling gains (mixed results; about 7 independent windows).
- Baselines use daily close-to-close realized variance; intraday HAR was not tested.
- The median weight tuned before 2017 (n0 = 6) is far from the 2017–2025 optimum (48); local information about the centre is unstable over time.
- XLE and FXE volatility indices could not be downloaded.

## Next highest-value experiments

1. **Done this campaign:** tests 11–14. Publishable summary in FINDINGS.md.
2. **Tail severity:** expected shortfall (Fissler–Ziegel score, Acerbi–Székely test) for short variance-swap losses.
3. **Done: E4 (test 15).** Remaining: VKOSPI, Hang Seng VI, a longer Nikkei VI history (no public source found).
4. **Why is the S&P 500's tail widest in 2017–2025?** Split by VIX level, and check against the 2018 and 2020 volatility events. This could be a paper on its own.
5. **Re-run on matured 2026–2027 data** as a genuine holdout, with the rule fixed now: pool for tails, blend (n0 = 6) or pool for the median.
6. **Which pool members matter:** drop the S&P 500 or one ETF at a time, to see whether the pool's value is diversification or one market.

## Files

PREREG.md / RESULTS.md (pilot 1), PREREG2.md / RESULTS2.md (pilot 2), PREREG3.md / RESULTS3.md (test 3),
PREREG4.md / RESULTS4.md (test 4), PREREG5.md / RESULTS5.md (pilot 5), PREREG6.md / RESULTS6.md (test 6), PREREG7.md / RESULTS7.md (test 7, E1–E3), PREREG8.md / RESULTS8.md (test 8), PREREG9.md / RESULTS9.md (test 9, model check), PREREG10.md / RESULTS10.md (test 10, jumps), PREREG11–13 / RESULTS11–13 (tests 11–14), PREREG15 / RESULTS15 (test 15, international), FINDINGS.md, PAPER_PROPOSAL.md. Code: pilot.py, pilot2.py, robustness.py, build_panel.py,
tail_similarity.py, joint_tail.py, build_features.py, pilot5.py, tune_n0.py, e123.py, stability8.py, sv9.py, sv10.py, state11.py, holdout12.py, es13.py, build_intl.py, intl15.py. Runs under results/ (one directory each, never overwritten). Vendor
downloads and the derived panel are git-ignored.
