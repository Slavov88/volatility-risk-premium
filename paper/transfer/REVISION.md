# Research and replication notes for the 13 December 2026 revision

The paper studies the use of S&P 500 history in place of EWZ history to calibrate a median forecast for the traded share. The historical mean coverage difference of 28.34 percentage points spans a considerable change in the relationship. The 2025 gap was already 8.00 points, close to the 7.41 observed in the partial 2026 sample.

| Question | Result and supporting files |
| --- | --- |
| How did the gap and its attribution change? | The gap averaged 39.1, 28.3 and 17.6 points in successive three-year periods from 2017. On the same periods the fixed-budget option component was 16.7, 12.4 and −6.6 points. [Annual and subperiod results](replication/revision/periods.csv) · [Block-length sensitivity](replication/revision/paired_intervals.csv) |
| Could a single episode or window length explain it? | With 1,000 observations required after deleting an episode, both deletions retain a positive gap on matched dates. Reducing the floor to 500 preserves all original dates and gives 27.2 or 27.0 points. On the 1,206 dates eligible for full three-, five- and ten-year histories the gaps are 16.0, 21.6 and 31.4. [Episode deletions](replication/revision/episode_deletions.csv) · [Lookbacks](replication/revision/lookbacks.csv) |
| Why was EWZ studied? | The original plan names EWZ as the single new test after five discovery markets, requires two decision criteria and forbids replacement. The more detailed investigation followed the outcome. The internal design predates acquisition according to the project record and has no external registration timestamp. Its SHA-256 is checked by the original analysis and by the current verifier. [Original design](replication/revision/original_market_design.txt) · [Original market results](replication/revision/original_markets.csv) |
| Where does EWZ rank in the later comparison? | Across eight ETFs on the same 1,284 dates, its 35.6-point gap ranks second after GDX. Including FXE, SLV and TLT puts EWZ third. SMH has insufficient history. The report lists each market's full available sample, common dates, U.S. and local hits, and volatility index. [ETF comparison](replication/revision/market_screen.json) · [Series URLs and digests](replication/revision/market_sources.json) |
| How much attribution comes from modeling choices? | We vary the exposure exponent and the level of EWZ's physical baseline in a 21-by-21 grid. Across six baseline models, the option factor accounts for 30–93% of the mean log-threshold difference. In coverage units the refitted 95% intervals are [14.4, 35.6] points at fixed notional and [−10.1, 23.7] at fixed budget. These intervals condition on market and model. [Exposure grid](replication/revision/exposure_grid.csv) · [Log thresholds](replication/revision/log_thresholds.csv) · [Refitted intervals](replication/revision/refit_intervals.json) |
| Does the choice of option measure matter? | On 1,510 common EWZ dates through 2022, the Cboe, model-free log-return and simple model-free constructions give gaps of 33.7, 26.8 and 25.6 points. Eleven fresh VXEWZ closes repeat the preceding session. Omitting repeats from estimation and scoring changes the matched gap by 0.13 points. The checks cannot recover intraday quote age or the sign of a strike-selection bias. [Option measures](replication/revision/option_methods.csv) · [Repeated closes](replication/revision/repeat_closes.json) · [Author's alternative measures](https://www.vilkov.net/data-code.html) |
| What changes on a fresh acquisition? | Four original dates lack a close in current Cboe VXEWZ history. On 2,258 matched dates two U.S. and three local decisions change. The new gap is 28.34 points. All 216 later dates retain both endpoint decisions. [Fresh-vintage report](replication/revision/fresh_replay.json) |
| What if the rule learns from MSCI Brazil? | On 2,221 dollar-benchmark outcomes, the U.S. rule covers 47.2% and the index-trained rule 57.6%. U.S. minus index-trained MAE is −0.0059 with a 126-session interval of [−0.0267, 0.0126]. The option signal remains VXEWZ. The offline verifier re-estimates each index median from its matured historical ratios. [Index fit](replication/revision/index_fit.json) · [Training ratios](replication/revision/index_training_ratios.csv.gz) |
| What does unadjusted implied variance predict? | Current EWZ implied variance covers 1,846 of 2,262 outcomes (81.6%) with normalized MAE 0.628. On the historical grid the U.S. threshold is below the local threshold every day. At 126 sessions the interval for local coverage minus 50% includes zero. In 2026 the interval for the difference in MAE includes zero. [Historical losses](replication/revision/historical_loss.json) · [Later losses](replication/revision/later_loss.json) |
| What can the reported trades establish? | We checked the six linked Brazilian notices and two U.S. trades directly in seven original daily archives. No contemporaneous two-sided executable quote accompanies the U.S. pair. The 0.226-point sensitivity is therefore reported without a claim about a typical spread. The transactions appear in Appendix C. [Transaction file hashes and IDs](replication/revision/transaction_source_check.json) |

## Run the revision

Start in `paper/transfer`. The paper's tables use the dated vintage shipped in the repository. The following commands distinguish re-scoring that vintage, refitting forecasts and re-downloading source data. The frozen public inputs are derived ratios or scores. The project does not redistribute bulk vendor prices.

```sh
python replication/verify.py
python -m pip install numpy matplotlib numba
python replication/revision_checks.py
python replication/refit.py
python replication/figures.py
```

The first command requires only the standard library. The revision run used NumPy 2.5.5, Matplotlib 3.11.2 and Numba 0.68.1. The default refit uses 999 draws. It assigns positive common weights to 126-session calendar blocks, applies the weights to the cash coefficients and calibration medians, and then recomputes coverage. We retain the calendar, the observed ratios, the maturity cutoff and the original availability rules. The lower, middle and upper entries in the JSON are the 2.5th, 50th and 97.5th percentiles across draws. The estimates in the text use the original unweighted data.

The [first-stage history](replication/revision/calibration_history.csv.gz) supplies, per market, trailing variance `b` in units of its initial observed value, subsequent/trailing variance `z`, and subsequent/implied variance `x`. Within-market normalization of `b` cancels from each weighted coefficient. The [original market inputs](replication/revision/original_median_inputs.csv.gz) give dated U.S. and target ratios for fitting the three-, five- and ten-year medians. The [alternative option panel](replication/revision/option_method_scores.csv.gz) gives dated historical thresholds and outcomes. It supports re-scoring each construction. Rebuilding the underlying option measures from individual quotes additionally requires option-surface data.

Use separate local cache and results directories for a new price vintage. Existing cache files are reused. An empty cache obtains a new acquisition. Public vendor endpoints can revise price histories and missing dates.

```sh
python replication/public_markets.py local-cache local-results
python replication/from_prices.py local-cache/fresh_daily.csv --comparison local-results/fresh_replay.json
python replication/check_trade_sources.py local-cache/trades
```

The revision used files acquired on 13 December 2026, with market observations through 10 December. The comparison report orders the four thresholds as U.S., local physical factor only, local option factor only, and fully local. The fresh-data test re-estimates the underlying variance histories and compares dated hit decisions with the archive. The transaction command validates selected fields in the raw daily ZIPs and updates their digest report.

Table 1 and the annual results use the original forecast calendar. Late-December 2025 origins can mature in January 2026. The 2026 extension ends with the 10 November origin. Some outcomes in that extension had already been seen during the project.
