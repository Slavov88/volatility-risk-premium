# Test 3 results: do the upper tails of R/Q match across markets?

Run `results/tail_20261213T212011Z`. Design and decision rule: [PREREG3.md](PREREG3.md). Background: [RESULTS2.md](RESULTS2.md).
Command: `python research/short_history_pooling/tail_similarity.py` (about 12 seconds; 1,999 paired block draws, block 126, seed 20261217).

## Pre-registered verdict — INCONCLUSIVE

| Criterion (2017–2025, 9 ETFs) | Count | Needed |
|---|---|---|
| Centre differs: Delta(0.50) > 0, 95% interval above zero | **9** | 5 |
| Tail equivalent within ±0.10 at the 90th / 95th | 0 / 0 | 5 / 5 |
| Tail different at the 90th / 95th | 0 / 0 | 5 (either) |

The same verdict holds with margins of 0.05 and 0.15. The test had no power to show equivalence: the median 90% interval half-width is 0.23 at the 90th percentile and 0.39 at the 95th. The S&P 500's top 5% of days in 2017–2025 come from only 9 separate episodes (5 in the FXI, GDX and SLV samples). I should have checked interval widths before choosing a ±0.10 margin; see the Deviations section of PREREG3.md.

## What the estimates show — OBSERVED, not significant market by market

Delta = log q_ETF − log q_SPX, 2017–2025 (point estimates):

| Quantile | Range across the 9 ETFs | Sign |
|---|---|---|
| 0.50 | +0.17 to +0.48 | + in 9/9 (all significant) |
| 0.75 | +0.10 to +0.35 | + in 9/9 |
| 0.90 | −0.03 to +0.21 | mixed, near zero |
| 0.95 | −0.33 to −0.14 | − in 9/9 |
| 0.975 | −0.73 to −0.17 | − in 9/9 |

The point estimates describe **crossing distributions**, not matching tails. Each ETF's ratio R/Q is higher than the S&P 500's at the centre, about equal near the 90th percentile, and lower further out. The S&P 500's distribution is more spread out: implied variance overstates realized variance more in ordinary months, and understates it more in shocks.

The same pattern appears excluding 2020 and in 2017–2019 (Delta(0.95) negative in 9/9). 2020–2022 is mixed, and in 2023–2025 Delta(0.95) is negative in 5 of 6.

Caution: every Delta shares the same S&P 500 sample. One S&P draw that happens to have heavy tails moves all nine gaps together, so 9-of-9 sign agreement is **not** nine independent confirmations.

## Revisiting pilot 2's observation

Pilot 2 found S&P-calibrated forecasts covering 85–91% at the 90th percentile and 95–97% at the 95th. Test 3 suggests why. The 90th percentile sits near the crossing point, so coverage there is close to nominal almost by coincidence. At the 95th the S&P quantile is higher, so S&P calibration over-covers slightly, as observed. So "S&P history gets the tail right" overstates it. "S&P history gives conservative tail thresholds above about the 90th percentile" fits both tests. Status: CONJECTURED, consistent with two analyses on one period, not tested by a powered test.

## Mechanism check: shared tail shocks — OBSERVED

On S&P 500 tail days (top 5% of R/Q), the share of days on which the ETF is also in its own top 5%, against 5% under independence (`exploratory_co_exceedance_nonempty.csv`):

| | EEM | EFA | FXI | TLT | GDX | EWZ | SLV | GLD | USO |
|---|---|---|---|---|---|---|---|---|---|
| Co-exceedance | 74% | 74% | 53% | 43% | 41% | 40% | 38% | 38% | 35% |
| 95% interval | 52–89 | 45–92 | 3–78 | 10–70 | 0–89 | 7–69 | 0–82 | 0–71 | 0–64 |

The tail is strongly shared for the broad equity ETFs (EEM, EFA); the intervals exclude 5% for EEM, EFA, TLT and EWZ. For commodities they are wide and include independence. Shared global shocks are a plausible part of the tail story for equities, but not established for commodities.

## Status

- **PROVED / VERIFIED:** nothing new.
- **OBSERVED, robust across 9 markets:** the centre of R/Q differs from the S&P 500's (significant 9/9).
- **OBSERVED, not individually significant:** the distributions cross near the 90th percentile, and the S&P 500 has the heavier upper tail.
- **Retired:** pilot 2's reading that the tails match. Replaced by the crossing interpretation above.

## What would settle it

- **More episodes, not more days:** the tail rests on 9 shock episodes. Extend backwards to the start of each index (VXEEM, VXEWZ and others start 2011; GVZ and OVX 2008–2009; the S&P 500 and VIX to 1990), and include 2026–2027 as it matures.
- **A pooled test across markets** that models the common S&P leg directly, for example a joint bootstrap of all nine gaps tested for a common sign at the 95th percentile, instead of nine separate tests.
- **Check the power first:** before pre-registering an equivalence margin, compute the interval width it requires.

## Update after test 4

[RESULTS4.md](RESULTS4.md) tests the crossing pattern on a pre-2017 holdout with a joint bootstrap. The centre gap replicates (+0.24 [+0.15, +0.35]). The dispersion gap does not reach significance (+0.12 [−0.05, +0.68]), and ETFs are significantly higher at the 90th percentile before 2017. The crossing interpretation above appears specific to 2017–2025.
