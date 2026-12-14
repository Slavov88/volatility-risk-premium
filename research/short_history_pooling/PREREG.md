# Pilot: borrowing calibration across markets when local history is short

Written 2026-12-13 before any test-period result was computed. Base commit `a3d92ad` (dev, tag `arxiv-v1`).
Changes after the first run go in the "Deviations" section below; this design text is not edited.

## Question

When a market's own history of realized/implied variance ratios is short, does borrowing
history from other markets improve quantile forecasts of the next 30-day ratio, and does the
benefit grow toward the upper tail?

## Hypothesis (CONJECTURED)

The benefit of pooling falls with local history length and rises with the quantile level.
Mechanism: bias–variance trade-off. Local quantiles are noisy because volatility clusters
(about 12 independent 30-day windows a year), and tail quantiles depend on a few episodes.
Borrowing adds a cross-market bias (the EWZ/U.S. threshold ratio is 1.13–1.55 in the paper).

## Data

`paper/transfer/replication/revision/original_median_inputs.csv.gz`: dated ratios R/Q for the
S&P 500 (`spx_rv_iv`) and six targets (`target_rv_iv`): nasdaq, dow, russell, GLD, EEM, EWZ.
`calibration_history.csv.gz` supplies EWZ's trailing-variance ratio for the option-free baseline.
No new data is downloaded.

## Forecasts

For target market m, origin t, quantile level tau and local history length L months:
training origins s satisfy `t - window <= s` and `s + 30 days < t` (outcome matured).

| Name | Training data |
|---|---|
| LOCAL(L) | m's own ratios, window L months. **Strongest relevant baseline.** |
| SPX | S&P 500 ratios, 60-month window (the paper's U.S. rule). |
| POOL | S&P 500 plus the five other targets (m excluded), 60-month window, each market's observations concatenated. |
| SHRINK(L) | **Primary method.** log q = w log q_LOCAL(L) + (1 - w) log q_POOL, w = n / (n + n0), n = number of nonoverlapping 30-day local windows (= floor(L_days_matured / 30)), n0 = 12, fixed in advance, not tuned. |
| NOOPT(L) | EWZ only. Option-free: forecast of R/Q = (b_t / Q_t) x quantile of R/b over the local window L. Uses trailing variance b, no implied-variance calibration. |

Empirical quantiles use numpy's default linear interpolation. The paper's rule is SPX vs LOCAL(60) at tau = 0.5.

Grid: tau in {0.50, 0.90, 0.95}; L in {6, 12, 24, 36, 60} months.

## Evaluation

- Test origins: 2017-01-01 to 2025-12-31 (the paper's historical sample). 2026 origins are reported separately as a later sample.
- Loss: pinball (quantile) loss in units of current implied variance, the paper's normalization.
- Primary statistic: D = mean loss(LOCAL(L)) - mean loss(method); positive means the method is better.
- Uncertainty: paired circular block bootstrap over test dates within each market, block 126 sessions, 1,999 draws, seed 20261213. 95% percentile interval.
- Calibration: coverage (share of outcomes at or below the forecast) with the same bootstrap; Kupiec and Christoffersen tests on the first-eligible nonoverlapping subsample (30-day spacing).

## Kill criterion (fixed in advance)

At L = 12 months, the direction **survives** only if SHRINK has D > 0 with the 95% interval
excluding zero at **both** tau = 0.90 and tau = 0.95 in **at least 3 of the 6** markets.
Otherwise the direction is killed: the paper's "calibrate locally" finding stands, and the
short-history reframing is dropped.

POOL and the other cells of the grid are secondary and exploratory.

## Known limitations, stated in advance

- The six markets are not independent tests: nasdaq, dow and russell are U.S. equity indices highly correlated with the S&P 500, which is itself in every pool.
- Overlapping 30-day outcomes make daily observations dependent; only the block bootstrap and the nonoverlapping subsample address this.
- Six markets and one test period are a pilot, not a paper-level result.
- The option-free baseline exists only for EWZ in the released files; a HAR-RV baseline needs daily data and is out of scope here.

## Deviations

1. Before the first full run, a filter bug was fixed (`endswith(str(L))` matched LOCAL6 to L = 36). No results had been computed; the sanity check ran after the fix.
2. After the pre-registered run `run_20261213T210449Z`, `robustness.py` was added as **exploratory**: L = 12 results excluding 2020, by three-year subperiod and in 2026, plus the share of days on which SHRINK wins. These checks were chosen after seeing the main result and do not change the verdict.
3. The 2026 later sample has 215 dates, not 216: the last origin's outcome is not in the released ratio file.
