# Transferring an S&P 500 Variance Calibration to EWZ

Venelin Mirchev and Aleksandar Slavov, 14 December 2026.

[Read the paper](main.pdf) · [LaTeX source](main.tex) · [Download the arXiv source package](arxiv-source.tar.gz) · [Submission metadata](arxiv-metadata.txt)

Annual coverage and calibration appear together on the opening page. Figure 2 pairs baseline sensitivity with the refitted intervals. The data and estimates come from the [13 December edition](https://github.com/Slavov88/volatility-risk-premium/tree/arxiv-v1/paper/transfer). The article and technical appendices are in one PDF. The archive contains the manuscript and all three vector figures, with bibliography entries in the TeX source. It builds independently of the research code. All paths below are relative to this directory.

The [revision and replication notes](REVISION.md) cover the annual results, market selection, refitted intervals, alternative option measures and the independent price replay. The earlier S&P study remains available as a [separate manuscript](../integration/manuscript.md).

## Reproduce the reported comparisons

Run the following command using stock Python 3.10 or later. No credentials, market-data subscription or network connection are needed for this step.

```sh
python replication/verify.py
```

| Evidence | What the public replay starts from |
| --- | --- |
| Coverage, absolute loss, cash exposure and the 2026 comparison | [Forecast panel](replication/forecast_scores.csv.gz). Each row contains an origin, model, realized EWZ variance divided by current implied variance, and four historical median ratios. Multiplying all four by the same positive implied variance leaves every hit unchanged. |
| NAV, distributions and the MSCI benchmark | [Valuation scores](replication/valuation_scores.csv.gz) for all 2,262 original forecast dates. The [currency-clock scores](replication/currency_clock.csv) separately cover the 693 complete measured paths. |
| Brazilian contract status and accrued risk | [Lifecycle notices](replication/ibov_notices.csv) link each event to the original identifier and daily source. [Accrual statistics](replication/ibov_accrual.csv) give squared-return sums, original scheduled counts and cutoffs. The public check starts at those sufficient statistics for the floors. |
| Matched U.S. price restrictions | [Two original transaction fields and their source](replication/spx_pair.json), realized-volatility paths and [optimization certificates](replication/price_bounds). The offline verifier checks feasible weights and the bounding inequalities without an optimizer. |
| Emerging-market and U.S. volatility positions | [Fund position extracts](replication/fund_positions.json) identify the filing and its full-submission SHA-256 for each mark. The human-readable portfolio schedule documents directions and strikes, and the XML identifies the underlying and full-precision values. |

The historical controls return 623 and 1,264 hits on 2,262 dates. The later comparison returns 67 and 83 on 216 dates. The four counts under fixed variance notional are 623, 743, 1,309 and 1,264. Under a fixed initial risk budget they are 623, 1,182, 881 and 1,264. For the fund spread, the verifier reconciles the change in reported marks. For the U.S. pair, it verifies the two-moment restrictions and all 80 nonoverlapping starting offsets.

## Rebuild forecasts from daily prices

Supply a CSV with the header `date,spx,vix,ewz,ewz_iv`. Include one row per New York session, in ISO date format, from January 3, 2005 through December 10, 2026. Preserve missing observations as empty fields. Supply closing price levels and percentage-point volatility index closes. Use the traded EWZ closing price before distribution adjustment. In the 2005–2010 warm-up only closing prices are used. The historic and 2026 dated panels preserve the data vintage used in each period.

```sh
python replication/from_prices.py daily.csv
```

The program derives both realized-variance histories and the first-stage cash-balancing coefficients, applies the five-year windows and strict maturity cutoff, reconstructs the mixed medians, and, in exact-vintage mode, validates every threshold and hit for four baseline conventions on 2,478 origins. Revisions, rounding, corporate-action treatment and holiday rows can change a close replay. The HAR comparisons start from the published geometric and retransformed forecast scores in the offline replay.

| Series or record | Source and usage |
| --- | --- |
| U.S. index levels, VIX and EWZ implied volatility | [Cboe SPX](https://cdn.cboe.com/api/global/us_indices/daily_prices/SPX_History.csv), [Cboe VIX](https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv) and [Cboe VXEWZ](https://cdn.cboe.com/api/global/us_indices/daily_prices/VXEWZ_History.csv). The historic EWZ option series also used [Cboe via FRED](https://fred.stlouisfed.org/series/VXEWZCLS). The historical core used the project's archived SPX close series. |
| EWZ share, distributions and NAV | [iShares fund and benchmark](https://www.ishares.com/us/products/239612/ishares-msci-brazil-capped-etf) and [historical exchange prices](https://finance.yahoo.com/quote/EWZ/history/). Issuer NAV uses the published per-share mark. |
| Official comparison index | [MSCI end-of-day indexes](https://www.msci.com/end-of-day-data-search). Use MSCI Brazil 25/50, net return, USD (index code 702752), aligned to the NY price grid. Intraday FX inputs for the timing check require access to the underlying currency quotes. |
| Ibovespa and OTC records | [B3 daily index evolution](https://sistemaswebb3-listados.b3.com.br/indexStatisticsPage/daily-evolution/IBOV?language=en-us), [DTCC public dissemination](https://pddata.dtcc.com/ppd/search) and the original daily archive URLs in the lifecycle CSV. Dates in the paper refer to the search cutoff of December 11, 2026. |
| Fund spread and U.S. swap pair | [April N-PORT](https://www.sec.gov/Archives/edgar/data/1475712/000175272420123877/0001752724-20-123877.txt), [July portfolio and exhibit](https://www.sec.gov/Archives/edgar/data/1475712/000175272420194976/0001752724-20-194976.txt), [July amendment](https://www.sec.gov/Archives/edgar/data/1475712/000175272422132245/0001752724-22-132245.txt), [July 30 CFTC transaction archive](https://kgc0418-tdw-data-0.s3.amazonaws.com/cftc/eod/CFTC_CUMULATIVE_EQUITIES_2026_07_30.zip). |

Vendor price files and the research team's full source archive are held separately. The public release contains derived dated scores, author-computed historical path statistics and selected contract fields. For the earlier S&P study, see its [claim audit](../integration/claim-audit.md), [results](../integration/manuscript.md) and [provenance limitations](../integration/REPRODUCIBILITY.md).

## Build the paper and figures

Run `tectonic main.tex` or run `pdflatex main.tex` twice with a standard TeX Live installation. The public PDF and source archive were checked with Tectonic 0.17.0. All bibliography entries and cross-references are inside the manuscript. To redraw all figures from the archived tables and refit results, install NumPy and Matplotlib and run the following command. The archived rendering used NumPy 2.5.5 and Matplotlib 3.11.2.

```sh
python replication/figures.py
```

After changing the source or a figure, run `python package_source.py` to rebuild the upload archive. Run `python package_source.py --check` to compare its contents with the source tree.
