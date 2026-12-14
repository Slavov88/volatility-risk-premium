# Paper proposal: risk limits for short-volatility positions when the market has little history

Drafted 2026-12-14 for Aleksandar Slavov and Venelin Mirchev. It builds on the EWZ transfer paper
(`paper/visual-edition`, 14 December edition) and on pilots 1–6 in this folder. Every result is labelled
with a status. Nothing here is PROVED; the evidence so far is OBSERVED on one period (2017–2025).

> **Update 2026-12-14 after E1–E3 (RESULTS7.md):** E1 PASS, E2 PASS, E3 MIXED. The short-history case is
> confirmed in a launch design (9/9 ETFs). A fixed cross-market multiple of implied variance (about 1.8× at the 95th)
> did slightly better than the rolling pool, so the paper's rule may be simpler still. 95% limits did not bound
> March 2020 losses; a tail-severity section is needed. Next: stability of the multiplier, then E4.
>
> **Update after test 8 (RESULTS8.md), verdict MIXED:** the fixed multiple was never significantly worse than the rolling pool
> out of sample in 2006–2010, 2011–2016 or 2017–2025. The 90% multiple is stable (about 1.4×), but the 95% multiple is not
> pinned down (1.77× to 2.02× depending on the training years). Present the 95% level as a range, and make E4 the deciding test.

> **Update after test 10 (RESULTS10.md):** adding occasional variance jumps to the rough model gives 1.44× / 1.82×
> against 1.39× / 1.83× observed. The "why" section can rest on a rough-plus-jumps model.

> **Update after test 9 (RESULTS9.md):** a rough-volatility model calibrated to the data reproduces the 95% multiple
> (1.69 vs 1.83 observed); Heston does not (1.52, and the wrong state pattern). This supplies the paper's "why" section.

## 1. Why change the paper

The current paper shows that an S&P 500 median calibration under-covers EWZ (27.5% against 55.9%). This holds
up, but it is hard to use:

- Nobody would calibrate EWZ with S&P history when EWZ's own history exists.
- The gap is fading: 39 points in 2017–2019, 8 in 2025.
- The median is not the quantity a risk manager limits; the tail is.
- The mechanism (option premium against physical risk) is not identified, as the paper itself says.

## 2. The proposed paper

**Working title:** *How bad can next month's variance be? Tail limits for short-volatility positions in
markets with short histories.*

**The practical question.** A seller of volatility — a variance-swap dealer, a put-writing or covered-call
fund, an exchange or clearing house setting margin — needs a number every day: by how much can next month's
realized variance exceed today's implied variance, one month in ten or one in twenty?
That number is the 90th or 95th percentile of R/Q.

**Why R/Q is the right object.** A short variance swap struck near the implied variance Q pays N·(Q − R) at
maturity. Its loss per unit of strike is R/Q − 1. So the q-th percentile of R/Q is directly the q-level
value-at-risk of a short variance swap, in units of the strike. Volatility indices such as VIX are built to
approximate the variance-swap rate, so Q is a usable stand-in for the strike. This is an approximation; it is
weaker for ETF indices computed from American options. Standard VaR backtests (Kupiec, Christoffersen) then
apply without change.

**The problem it solves.** For a market with one year of history — a newly listed ETF, a new volatility index,
a new single-stock or crypto option market — the local tail estimate is unusable. In pilot 2, the 95th-percentile
limit from one year of EWZ's own data ranged from 0.92 to 20.1 times implied variance. A limit below 1 says
the seller loses nothing even in the worst month in twenty; a limit of 20 makes the position unsellable. The cross-market pool gave limits
between 1.44 and 2.20 over the same dates (OBSERVED).

**The contribution.**

1. **A simple, auditable rule.** The tail limit is the empirical quantile of R/Q pooled over the S&P 500 and
   other markets with volatility indices, over 60 months. It needs no model fitting and no local history.
2. **Evidence that it works.**
   - It is as accurate as five years of local data (pilot 5, test 6).
   - It beats 6 to 36 months of local data by 2–21% in tail pinball loss (test 6; 21% at 6 months, 12% at 12).
   - HAR and quantile-regression baselines do not beat it (pilot 5).
   - It passes standard VaR coverage tests in most markets (pilot 2: 95% limits covered 92.6–97.1%).
3. **A warning.** Using the S&P 500 alone is wrong at the centre: it misses the median in all 9 ETFs.
   This is the EWZ paper's result, generalised. In 2017–2025 it happened to be conservative in the tail.
   Before 2017 it was not (test 4), so the S&P alone is not a safe substitute.
4. **A time-variation finding.** The S&P 500's tail-to-median spread of R/Q has widened in every period since
   1990 (0.87 to 1.42 in log terms; test 4, descriptive). Limits learned in calm periods understate current
   tails, which argues for a pool refreshed on a rolling window.

**What the EWZ result becomes.** It becomes the motivating example in section 1, plus one table: borrowing
from one market fails, borrowing from many works.

## 3. Outline

| Section | Content | Evidence status |
|---|---|---|
| 1. Introduction | The seller's daily question; EWZ as the example; one-year 95% limits from 0.92× to 20× implied | OBSERVED, done |
| 2. R/Q as short variance-swap VaR | Payoff identity; approximation error of Q as a strike; Kupiec and Christoffersen backtests | Identity is exact; the approximation needs a short check (E2) |
| 3. Data | S&P 500 and 9 ETF volatility indices; international indices if approved (E4) | Built; E4 needs downloads |
| 4. Rules compared | Local (L months), S&P only, pool, shrinkage blend, HAR, quantile regressions, EVT tail, implied × constant | Most done; EVT and constant multiplier missing (E3) |
| 5. Launch study | Each market treated as newly launched at staggered dates, with k = 1–36 months of history | Partly done via the L windows; needs an explicit design (E1) |
| 6. Results | Accuracy, coverage, P&L of a short variance swap sized by each limit | Pinball and coverage done; P&L missing (E2) |
| 7. Time variation | Rising S&P tail spread; whether a recency-weighted pool helps | Descriptive only (E5) |
| 8. Genuine holdout | Rule fixed and timestamped now, scored on 2026–2027 outcomes | E6 |
| 9. Conclusion and use | A table of pooled limits; reproducible code | — |

## 4. Experiments, cheapest first

Each has a hypothesis, the strongest baseline and a kill criterion (AGENTS.md rule 2).

**E1. Launch study** (existing data, minutes).
- Design: for each ETF, pretend it launched on each of several dates. Give each rule only k months of its
  data, and score the next 12 months.
- Baselines: local k months; S&P only; implied × a fixed constant.
- Kill criterion: the pool fails to beat local-k for k ≤ 12 in at least 6 of 9 markets.

**E2. Turn losses into money** (existing data, minutes).
- Design: VaR backtest of a short 30-day variance swap struck at Q. Report exceedance rates, the
  Christoffersen test, expected shortfall beyond the limit, and P&L when position size is set by each rule's
  limit.
- Also check the gap between VIX² and a realized variance-swap strike, where a public source allows it.
- Kill criterion: the pooled 95% limit fails Kupiec or Christoffersen at 5% in 3 or more of the 9 markets.
  Pilot 2 already shows 2 of 18 tail cells failing at 5% (TLT), about what chance alone gives.

**E3. Stronger tail baselines** (existing data, under an hour).
- Design: add a generalised-Pareto (EVT) tail fitted to each market's own standardised ratios, filtered
  historical simulation, and the rule of thumb "limit = c × implied", with c tuned before 2017.
- Kill criterion: any of these beats the pool by more than 2% in the tail with an interval excluding zero.
  The paper would then be about that method instead.

**E4. Independent markets** (needs new downloads; ask first).
- The 9 ETFs all share the S&P 500 in the pool and are correlated. The value of pooling should be shown on
  markets with their own volatility indices and longer histories: VSTOXX, VDAX-NEW, Nikkei VI, VKOSPI, India
  VIX, and Deribit's bitcoin DVOL as a true "new market".
- Kill criterion: the pool beats local-12 in fewer than half of the new markets.

**E5. Recency weighting** (existing data, minutes).
- Design: does a pool with exponentially down-weighted old observations track the widening S&P tail better
  than a flat 60-month window? Tune the half-life on pre-2017 data only, as in test 6.
- Kill criterion: no gain over the flat pool.

**E6. Genuine holdout.**
- Design: write down the final rule now, timestamp it (a commit hash, or a public pre-registration), and score
  it on outcomes that mature in 2026–2027.
- This is the strongest credibility signal available.

## 5. Who would use it, and where to publish

- **Users:**
  - option-writing funds sizing positions in new underlyings;
  - dealers setting limits for variance swaps on less-traded indices;
  - exchanges and clearing houses margining newly listed volatility products;
  - anyone writing options on a market whose implied-volatility history began recently.
- **Deliverable:** the rule, a monthly table of pooled limits, and a reproducible script. All are small and
  auditable.
- **Venues** (to be checked against the final results): *Journal of Risk*, *Journal of Derivatives*,
  *Journal of Futures Markets*, *Quantitative Finance*. Pre-print on arXiv (q-fin.RM) first.

## 6. Honest risks

- Tail evidence rests on about 9 S&P shock episodes per decade. The 2017–2025 results could depend on
  2018, 2020 and 2022.
- The 2026 data so far do not confirm the pooling gains (mixed; about 7 independent windows).
- VIX-style indices on ETFs are only approximately variance-swap strikes.
- If E1–E3 pass but E4 fails, the paper weakens to "pooling works among U.S.-listed ETFs". That is still useful
  but narrower.

## 7. Alternative paper (if the risk-limit paper fails its kill criteria)

*Is the volatility risk premium becoming more tail-heavy?* This paper would study the S&P 500's widening
R/Q tail since 1990 (test 4):
- whether it is concentrated in a few events (2018, 2020, August 2024);
- whether it is linked to the level of VIX;
- whether it changes what a constant-premium model predicts.

It is more academic and less directly usable, but it stands on longer data (35 years).
