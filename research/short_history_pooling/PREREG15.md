# Test 15 (E4): does the frozen multiplier hold in non-U.S. and crypto markets?

Written 2026-12-14 after downloading and building the data, and before computing any quantile, coverage or loss
of R/Q for these markets. Only counts, date ranges and the range of index levels were inspected. Changes after
the run go in "Deviations"; this design text is not edited.

## Data (downloaded 2026-12-14, raw bytes and hashes in `data_cache_intl/download_manifest.json`)

| Market | Volatility index (source) | Underlying (source) | Origins | Period |
|---|---|---|---|---|
| VSTOXX | V2TX (STOXX history file) | EURO STOXX 50 (Yahoo) | 4,904 | 2007-03 to 2026-11 |
| VDAX | VDAX-NEW, V1X (STOXX history file) | DAX (Yahoo) | 5,520 | 2005-02 to 2026-11 |
| INDIAVIX | India VIX (Yahoo) | Nifty 50 (Yahoo) | 4,562 | 2008-03 to 2026-11 |
| ASXVIX | S&P/ASX 200 VIX, XVI (Yahoo) | S&P/ASX 200 (Yahoo) | 4,764 | 2008-01 to 2026-11 |
| NIKKEIVI | Nikkei Stock Average VI (Nikkei CSV, 2023 onward only) | Nikkei 225 (Yahoo) | 935 | 2023-01 to 2026-11 |
| BTC | Deribit DVOL BTC | BTC-USD (Yahoo, 7-day market) | 2,059 | 2021-03 to 2026-11 |
| ETH | Deribit DVOL ETH | ETH-USD (Yahoo) | 2,059 | 2021-03 to 2026-11 |

R/Q built by `build_intl.py` with the repository's `market_ratios`, the same function as for the U.S. panel.
Origins whose 30-day window has a price gap over 7 days are dropped (21 in total). None of these markets was used
in any earlier test.

## The frozen rule (from PREREG12)

FIXED: c_0.90 = 1.3708, c_0.95 = 1.7848 times current implied variance.

## Primary decision

For each market, on all its origins: exceedances of FIXED at the 95% level on nonoverlapping origins, Kupiec
test. The five equity-index markets (VSTOXX, VDAX, INDIAVIX, ASXVIX, NIKKEIVI) and the two crypto markets are judged
separately.

- **Equity indices: GENERAL** if at most one of the five rejects at 5% and the pooled nonoverlapping exceedance
  rate of the five lies in [3%, 7%]. Otherwise **NOT GENERAL**, with the direction reported.
- **Crypto: GENERAL / NOT GENERAL** by the same rule applied to the two series, allowing no rejection.

## Secondary (no pass/fail)

- The 90% level, same test.
- Each market's own empirical q90 and q95 of Y, with a circular block bootstrap interval (block 126, 1,999 draws,
  seed 20261230), against the frozen 1.371 and 1.785.
- **Real launch study:** for each market, the first 24 months of its history, scoring FIXED against the market's own
  expanding history (at least 20 matured observations). Tail pinball loss, tau ∈ {0.90, 0.95}, 1 − loss(FIXED)/loss(LOCAL).
- Expected-shortfall ratio for FIXED: mean Y over 95% exceedances divided by the frozen ES (3.198 from test 13).

## Known limitations

- Yahoo index series may contain errors; STOXX and Nikkei files are official but undocumented in format.
- Nikkei VI covers only 2023–2026 (about 45 nonoverlapping windows); crypto about 70 each.
- Crypto trades every day, so its 30-day windows hold about 30 returns rather than about 21.
- Equity-index volatility indices use European- or Asian-style index options; DVOL uses Deribit options. All
  follow a VIX-style construction, but their methods differ.

## Deviations

(none yet)
