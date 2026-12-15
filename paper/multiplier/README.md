# The Shared Variance Multiplier Hypothesis

Venelin Mirchev and Aleksandar Slavov, 15 December 2026. Revised preprint for coauthor review.

[Read the paper](main.pdf) · [LaTeX source](main.tex) · [arXiv source archive](arxiv-source.tar.gz) · [Submission metadata](arxiv-metadata.txt)

The paper tests a fixed forecast of the upper tail of 30-day realized variance. Its companion [EWZ study](../transfer/main.pdf) examines the median. This revision uses one pair of fixed multipliers, expresses swap losses per unit of strike, and measures sampling uncertainty across markets on the same calendar.

## Reproduce the revision

From this directory in a checkout of the repository, run the following commands. The replay was checked with Python 3.13, NumPy 2.5.5, pandas 2.3.3 and SciPy 1.18.1.

The archived run used one OpenBLAS thread. Set `OPENBLAS_NUM_THREADS=1` before starting Python to reproduce the stored decimal precision on this build. A multithreaded rerun changed 17 floating-point values by at most 1.2e-16. All plotted values and manuscript rounding agreed.

```sh
python replay.py
python make_data.py
python package_source.py --check
```

[The panel](ratios.csv.gz) contains market, origin, realized-to-implied variance ratio and a flag for U.S. observations eligible for the Test 11 calibration. [The replay](replay.py) checks the panel digest, reconstructs the filter-based and full-sample multipliers, and applies the fixed rule to the original dated forecast rows. It verifies the original target-excluded results and compares the rebuilt foreign series with the archived market counts, coverage and 95th percentiles. No private cache is needed for these steps.

- [Estimates](estimates.json) stores point estimates and intervals as arrays in the order estimate, lower bound, upper bound. Coverage and gain are fractions. Positive gain means lower forecast loss. The combined score averages proportional pinball-loss reductions over the 90th and 95th percentiles. The separate 95th-percentile score is also available.
- [Figure inputs](data) are generated from these estimates, the dated ratios and the original model runs. [Archived experiments](../../research/short_history_pooling/results) preserve the earlier specifications. In the revised comparisons, FIXED always uses the same pooled forecasts. CONST denotes the original rule estimated separately after excluding each target.
- The ETF launch and competitor forecasts come from test 7. The U.S. calibration is the one used by tests 11 and 12, with the tail mean recomputed on that same sample. Rolling tail-mean forecasts are from test 13. FZ0 is scored on the negative variance ratio. For a stylized short swap with strike equal to implied variance, subtract one from the ratio quantile or conditional tail mean to express either in loss units per unit of strike.
- We preserve test 15's within-market sequence of nonoverlapping origins, then select those dated 2017 onward. The calendar bootstrap resamples all markets together using contiguous circular blocks of 3, 6 or 12 months. The paper reports six months as the main specification. The foreign short-history exercise resets each local history after calibration. Its first two years are simulated starts, including for mature markets.

## Input provenance

[Input hashes](inputs.json) identify the cached U.S. prices and the international sources fetched again on 15 December. The U.S. hashes match the [EWZ source manifest](../transfer/replication/revision/market_sources.json). International URLs and original hashes are in the [test 15 manifest](../../research/short_history_pooling/results/intl15_20261214T164957Z/manifest.json). The rebuilt international panel has a different byte digest. All seven market counts, 90% and 95% coverage rates, nonoverlapping 95% breach counts and point estimates of the 95th percentile agree with the archived summaries within the replay tolerances.

To rebuild from source files, populate the ignored `data_cache` and `data_cache_intl` folders under [short_history_pooling](../../research/short_history_pooling) using the respective manifests and their filenames. Place the international file records in `data_cache_intl/download_manifest.json`. Run `build_panel.py`, `build_features.py` and `build_intl.py` there, then run `python replay.py --export-panel YYYY-MM-DD` here with the actual international retrieval date. The export replaces the derived panel and hashes. Refreshed provider histories may differ from the study vintage.

## Build the paper

Run `tectonic main.tex` or compile with pdfLaTeX twice. TikZ and pgfplots read the tables in `data/`. Run `python package_source.py` to rebuild the archive after a change. The supplied archive was compiled separately with Tectonic 0.17.0 and compared page by page with the six-page PDF. The metadata suggests q-fin.RM with a q-fin.ST cross-list.

The [original working draft](https://github.com/Slavov88/volatility-risk-premium/tree/baaa620467702ac61fb226a84323219237b0bc30/paper/multiplier) proposed a wider literature review, an independent coauthor replication, comparisons with traded variance-swap strikes and a future 2027 evaluation. The present analysis concerns index-based forecasts. The dated protocols and results were first committed together, and the common-rule replay and post-2016 checks are retrospective.
