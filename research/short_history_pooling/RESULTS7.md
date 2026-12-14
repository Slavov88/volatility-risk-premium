# Test 7 results: launch study (E1), short variance-swap backtest (E2), stronger tail baselines (E3)

Run `results/e123_20261214T151529Z` (seed 20261222, 1,999 draws, block 126; manifest.json holds the command,
environment and input hashes). Design: PREREG7.md, written before the run. Runtime 2 min 7 s.

Deviation: one edit before the first and only run. CONST's training set was changed from "outcomes
matured by 2016-11-30" to "origins up to 2016-11-30", to match the PREREG7 text. No statistic had been
computed.

All results are OBSERVED on 2017–2025, nine correlated ETFs. Nothing here is proved.

## Verdicts

| Experiment | Pre-registered verdict | In one line |
|---|---|---|
| E1 launch study | **PASS** | For a newly launched market, the pool beats its own 3–12 months of history in all 9 ETFs |
| E2 money terms | **PASS** | POOL's 95% limit fails a coverage test in 1 of 9 ETFs (TLT), against 3 allowed |
| E3 stronger baselines | **MIXED** | No challenger beats the pool by 2%, but a fixed multiplier learned before 2017 is slightly and significantly better |

## E1. Launch study

16 launch dates (January and July, 2017–2024); each scored on the following 12 months. Tail loss reduction of
each rule against the market's own k months of history (expanding over the year), mean over 9 ETFs, joint 95%
intervals.

| History k | POOL | SPX only | CONST | ETFs where POOL is better |
|---|---|---|---|---|
| 3 months | +15.9% [+6.4, +34.4] | +15.4% [+3.8, +30.1] | +16.8% [+7.3, +36.5] | 9 of 9 |
| 6 months | +16.3% [+3.3, +42.7] | +15.9% [+3.5, +39.3] | +17.2% [+3.7, +44.3] | 9 of 9 |
| 12 months | +10.9% [+2.3, +30.3] | +10.3% [+3.8, +25.3] | +11.8% [+2.8, +32.5] | 9 of 9 |
| 24 months | +3.7% [+1.0, +10.4] | +3.0% [−2.9, +5.5] | +4.7% [+1.4, +14.0] | 8 of 9 |
| 36 months | +2.2% [−0.0, +5.1] | +1.6% [−8.9, +4.7] | +3.3% [+1.5, +8.4] | 7 of 9 |

- Borrowing beats local history for every ETF at 3, 6 and 12 months. The advantage is about 16% up to six
  months, 11% at a year, and nearly gone by three years.
- At 24 and 36 months, EWZ is the one ETF where its own history wins (−1.5%, −2.3%); TLT is also slightly
  negative at 36 months.

## E2. Short variance-swap backtest

A short 30-day variance swap struck at implied variance loses (R/Q − 1) per unit of strike. The 95th-percentile
limit is its 95% value-at-risk. With POOL, the median limit was about 1.83× implied variance.

**Coverage.** POOL's 95% limit was exceeded on 2.9–7.4% of days across the 9 ETFs. Kupiec or Christoffersen
rejections at 5% (nonoverlapping windows):

| Rule | 95% limit | 90% limit |
|---|---|---|
| POOL | 1 (TLT, clustering) | 1 (TLT) |
| CONST | 2 (EEM, TLT) | 2 (EWZ, EEM) |
| SPX | 1 (TLT) | 0 |
| LOCAL12 | 1 (GLD) | 1 (EEM) |
| LOCAL60, EVT_LOCAL60, COND_POOL | 0 | 0 |

LOCAL12 is rejected rarely only because 108 windows give little power. Its exceedance rates are 7.4–9.3% at the
95% level in every ETF.

**Money: positions sized so the 95% VaR equals one unit of risk budget.** Results on nonoverlapping monthly
windows, averaged over the 9 ETFs:

| Rule | Budget breached | Worst month (budgets) | Mean P&L | Mean/sd |
|---|---|---|---|---|
| POOL | 4.5% | −7.2 | +0.21 | 0.24 |
| CONST | 4.1% | −7.2 | +0.21 | 0.25 |
| SPX only | 3.0% | −4.7 | +0.24 | 0.33 |
| LOCAL60 | 5.1% | −8.6 | +0.27 | 0.25 |
| LOCAL12 | **7.4%** | −8.6 (−21.4 at worst) | +0.87 | 0.38 |

- **A 95% limit does not bound the loss.** In each rule's worst month the average ETF lost 4.7 to 8.6 budgets,
  and up to 21 for one ETF. The worst outcomes come from origins around 19 February 2020, whose 30-day windows
  cover the March 2020 crash; realized variance reached 11 to 25 times the pooled 95% limit (TLT, EWZ). The paper must add expected shortfall and
  stress losses alongside VaR.
- **Short local history earns more by taking more risk.** LOCAL12's limits are often too low. On 8.3% of windows
  they were below 1.05× implied, so the 5% sizing floor bound: 20 units of position per unit of budget, about
  16 times the size POOL gives.
  The 2017–2025 premium paid for that, but LOCAL12 breached its budget 7.4% of the time against a target of 5%.
  This is the clearest practical argument against short local history.
- **S&P-only limits were the most conservative in 2017–2025**: fewest breaches and the smallest worst loss. Test 4
  found that this did not hold before 2017, so it is period-specific.

## E3. Stronger tail baselines (against POOL)

| Challenger | Tails | 90th | 95th | Median |
|---|---|---|---|---|
| CONST (fixed 1.37× / 1.83× of implied, learned to 2016) | **+1.4%** [+0.1, +5.3] | +0.8% [−0.3, +3.4] | **+2.1%** [+0.3, +7.2] | −0.2% [−0.9, +0.2] |
| EVT on the pool | **−0.5%** [−1.9, −0.1] | −0.1% [−0.3, +0.2] | **−0.9%** [−3.6, −0.1] | — |
| EVT on own 60 months | −1.3% [−5.1, +0.0] | −0.6% [−3.6, +0.5] | **−2.0%** [−7.1, −0.4] | — |
| COND_POOL (by implied-vol regime) | −0.7% [−3.3, +0.4] | −0.5% [−1.9, +0.5] | −1.0% [−5.0, +0.4] | −0.1% [−0.4, +0.3] |
| LOCAL60 | −0.9% [−3.7, +1.1] | −0.7% [−3.4, +0.4] | −1.0% [−4.2, +2.0] | −0.4% [−3.2, +0.7] |
| SPX only | −0.5% [−9.9, +2.5] | −0.4% [−3.4, +1.3] | −0.6% [−17.4, +4.5] | **−8.8%** [−15.4, −4.9] |
| LOCAL12 | **−15.1%** [−73.8, −1.5] | −6.9% [−30.5, +0.1] | **−23.3%** [−117, −3.2] | **−2.5%** [−6.5, −0.7] |

Bold: interval excludes zero. Positive means better than POOL.

- Fitted tail models (EVT) and conditioning on the volatility regime do **not** improve on the plain pool.
- **A fixed number does slightly better than the rolling pool.** The fixed limits are 1.37× implied variance at
  the 90th and 1.83× at the 95th, learned from 2005–2016 pooled data. They beat POOL in the tail in 8 of 9 ETFs
  (FXI is level). The 2% switch threshold is crossed at the 95th level alone, not on the pre-registered
  tail average, so the verdict is MIXED. CONST also fails a coverage test in 2 ETFs at each level, one more
  than POOL.

## What this changes (interpretation; status in brackets)

1. [OBSERVED] **The rule is even simpler than proposed.** In 2017–2025 the pooled tail quantile of R/Q was
   almost a constant. A cross-market constant of about 1.4× (90%) and 1.8× (95%) implied variance was as good
   as anything tested. The value of "pooling" is that it reveals this constant. The local data's job is only to
   confirm it, not to estimate it.
2. [OBSERVED] **The short-history case is strong.** With up to a year of history, the market's own tail
   estimate is 11–16% less accurate, breaches risk budgets half as often again as intended, and on some days sizes
   positions about 16 times larger than the pooled rule.
3. [OBSERVED] **95% VaR is the wrong headline for sellers.** Losses beyond the limit reached 4.7–21 budgets in
   the March 2020 crash. The paper needs a tail-severity section (expected shortfall, stress scenarios).
4. [CONJECTURED] A constant cross-market ratio suggests R/Q tails have a common shape across asset classes
   (equities, bonds, gold, oil). This would be the scientifically interesting claim. It conflicts in part with
   test 4: the S&P 500's spread has widened since 1990. Whether a constant learned on one decade holds in the
   next must be tested on older and newer data (E4, E6).

## Next checks this suggests

- **Stability of the constant** (existing data, minutes): learn CONST on 2005–2010 and on 2011–2016 separately,
  and score each on the other period and on 2017–2025. Kill the "universal constant" reading if the two
  differ by more than the gap between POOL and LOCAL12.
- **Expected shortfall**: add a joint VaR–ES score (Fissler–Ziegel loss) and the Acerbi–Székely test.
- **E4 independent markets** (needs download approval) remains the main test of generality.
