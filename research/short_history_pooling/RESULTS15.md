# Test 15 results (E4): the frozen multiplier in non-U.S. equity markets and crypto

Run `results/intl15_20261214T164957Z` (seed 20261230). Design: PREREG15.md, written after building the data and
before computing any statistic of R/Q; no deviations. Data downloaded 2026-12-14 (`data_cache_intl/`, git-ignored;
hashes in `download_manifest.json`). All results OBSERVED; none of these markets was used before.

Frozen rule: limit = 1.371× (90%) or 1.785× (95%) current implied variance, learned on U.S.-listed data to 2016.

## Verdicts

- **Equity indices: GENERAL.** No market rejects at 5%. Pooled exceedance of the 95% limit over 997 nonoverlapping
  windows: 5.2% (Kupiec p = 0.76). At the 90% limit: 10.2%.
- **Crypto: NOT GENERAL.** BTC passes; ETH breaches the 95% limit 13% of the time (p = 0.01).

## Per market

| Market | Origins (windows) | 95% coverage, daily / nonoverlapping | Kupiec p, 95% | 90% coverage | Own q95 [95% interval] | ES ratio | Launch: fixed vs own history, first 2 years |
|---|---|---|---|---|---|---|---|
| VSTOXX (euro area) | 4,904 (236) | 93.6% / 94.1% | 0.52 | 89.5% | 2.08 [1.64, 2.74] | 1.16 | +16.0% |
| VDAX-NEW (Germany) | 5,520 (262) | 94.3% / 95.0% | 0.98 | 89.9% | 1.92 [1.56, 2.31] | 1.06 | +13.5% |
| India VIX | 4,562 (225) | 95.3% / 95.1% | 0.94 | 91.3% | 1.70 [1.42, 2.09] | 1.10 | +12.5% |
| ASX 200 VIX (Australia) | 4,764 (227) | 93.8% / 94.7% | 0.84 | 88.6% | 2.00 [1.59, 2.34] | 1.12 | +23.1% |
| Nikkei VI (Japan, 2023–) | 935 (47) | 93.8% / 95.7% | 0.81 | 89.1% | 2.13 [1.39, 8.88] | 1.87 | +4.7% |
| BTC DVOL | 2,059 (69) | 93.5% / 95.7% | 0.80 | 83.2% | 1.88 [1.66, 2.57] | 0.81 | +11.8% |
| ETH DVOL | 2,059 (69) | 87.8% / 87.0% | **0.010** | **78.1%** | 2.22 [1.87, 2.77] | 0.74 | +26.9% |

- "ES ratio": mean Y beyond the 95% limit divided by the frozen expected shortfall (3.20). 1 means calibrated.
- "Launch": tail pinball-loss reduction from using the fixed limit instead of the market's own expanding history,
  over its first 24 months.

## Reading

1. **The U.S.-learned 95% multiple transfers to five non-U.S. equity markets.** Those markets are the euro area,
   Germany, India, Australia and Japan, over 2005–2026. Daily coverage was 93.6–95.3%. Every market's own 95th
   percentile interval contains 1.785, with point estimates 1.70–2.13. The 90% multiple also held
   (88.6–91.3%, pooled 10.2%).
2. **For a newly launched market, the fixed limit beats the market's own history in its first two years** in all
   seven markets (+4.7% to +26.9% lower tail loss). This replicates the U.S. launch study (test 7 E1) on
   independent markets.
3. **Expected shortfall transfers too, approximately.** Realized severity beyond the limit was 1.06–1.16 times the
   frozen ES in the four long equity series. It was 1.87 for Nikkei, on a short 2023–2026 sample (cause not
   examined).
4. **Crypto is different.** Bitcoin happens to pass at 95%. Ether's tail is heavier (own q95 2.22 [1.87, 2.77]), and
   90% coverage is far too low for both coins (78–83%). Crypto volatility indices are not covered by the rule.

## Caveats

- Euro STOXX 50, DAX, Nifty, ASX 200, Nikkei and coin prices come from Yahoo. The index levels looked plausible
  (checked ranges only). VSTOXX, VDAX-NEW and Nikkei VI come from the official publishers' files.
- The equity markets are correlated with each other and with the S&P 500 (2008, 2020 and 2022 are shared shocks),
  so five markets are not five independent confirmations.
- Nikkei VI covers only 2023–2026.
