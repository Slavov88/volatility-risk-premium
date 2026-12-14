# Findings worth publishing: one number for short-volatility tail risk

Prepared 2026-12-14 at the end of an autonomous campaign (tests 1–15 in this folder). Updated after test 15 (E4):
the U.S.-learned multiplier holds in five non-U.S. equity markets. Every claim below points to
its pre-registered test and carries a status. Nothing here is PROVED. "OBSERVED" means an out-of-sample empirical
result on U.S.-listed data; "COMPUTATIONALLY OBSERVED" means seeded simulation.

## Working title

*A Cross-Asset Multiplier for Short-Volatility Tail Risk: 1.8 Times Implied Variance*

## Draft abstract

How much can next month's realized variance exceed today's implied variance? This is the loss on a short
variance swap. Across the S&P 500 and nine ETF volatility indices covering equities, commodities and Treasuries,
the 95th percentile of the realized-to-implied variance ratio is about 1.8. One multiplier learned on 2005–2016
data gives 95% value-at-risk limits with 92.7–97.3% coverage per series in 2017–2025. It holds in three later
or earlier holdouts: 2026, a volatility index launched in 2025 (SMH), and the S&P 500 in 1990–2004. Without
any re-estimation, it also holds in five non-U.S. equity markets: euro area, Germany, India, Australia and Japan
(pooled 95% exceedance 5.2% over 997 independent months). It fails for ether.
Its accuracy matches or beats rolling cross-market pools, extreme-value tails and state-conditioned limits.
For a market with up to a year of history, it cuts tail forecast loss by 12–17% against the market's own data,
which breaches risk budgets half again as often as intended. The multiplier cannot be distinguished across
asset classes (1.85 equity, 1.83 commodity, 1.74 bonds). A rough-volatility model with occasional variance jumps,
calibrated only to the dynamics of realized variance, reproduces it (1.82). The 90% multiplier drifts with the
era, and expected shortfall was underestimated by 50% in 2017–2025 because of the 2020 crash.

## Claims and evidence

| # | Claim | Evidence | Status |
|---|---|---|---|
| 1 | Short local history is a poor basis for tail limits | Launch study: pool beats own 3–12 months in 9/9 ETFs, 11–16% lower tail loss (test 7 E1, PASS); own 12 months breach a 95% budget 7.4% of the time (E2) | OBSERVED |
| 2 | A fixed multiple of implied variance (about 1.8× at 95%) is as good as any adaptive rule tested | Ties or beats the rolling pool, EVT, regime-conditioned pools, HAR and quantile regressions (pilot 5, tests 7 E3, 8, 11) | OBSERVED |
| 3 | The 95% multiple holds out of sample in time and in a new market | 2026: 92.6%; SMH (2025 launch): 91.4%; S&P 500 1990–2004: 98.5%; no Kupiec rejection at 5% (test 12, PASS) | OBSERVED |
| 4 | It is the same across asset classes | Training multiples 1.85 / 1.83 / 1.74; no significant difference; cross-use changes loss by at most 1% (test 14, UNIVERSAL) | OBSERVED, low power |
| 5 | Fixed VaR plus ES is the best severity forecast, but ES needs a stress add-on | FZ0 score beats all rolling rules (test 13, PASS); realized ES 1.52× forecast, 60% of the excess from early 2020 | OBSERVED |
| 6 | Rough volatility plus jumps explains the 1.8 | Model calibrated to two moments of realized variance predicts 1.44× / 1.82× against 1.39× / 1.83× (test 10); Heston gives 1.52× and the wrong state pattern (test 9) | COMPUTATIONALLY OBSERVED; explanation CONJECTURED |
| 8 | The U.S.-learned multiple transfers to non-U.S. equity markets and to newly launched markets abroad | VSTOXX, VDAX-NEW, India VIX, ASX VIX, Nikkei VI: no Kupiec rejection, pooled 95% exceedance 5.2% (997 windows), 90% 10.2%; the fixed limit beats each market's own history in its first two years (+5% to +23%) (test 15, GENERAL) | OBSERVED |
| 9 | Crypto is outside the rule | ETH 95% coverage 87.0% (p = 0.01); 90% coverage 78–83% for BTC and ETH (test 15, NOT GENERAL) | OBSERVED |
| 7 | No state adjustment is needed | Stressed-state pattern not replicated out of sample; state-dependent limits gain 0.4% [−0.3, +1.2] (test 11) | OBSERVED |

## What is not supported (must be stated)

- The 90% multiple drifts with the era: too tight in 2026 (83.9% coverage), too loose in 1990–2004 (95.8%) (test 12).
- In 2026, each series' own 12 months beat the fixed limit by 11% (test 12). Borrowing does not always win.
- Coverage drops to 92.6% in stressed states (test 11).
- The 95% multiple learned on 2005–2010 alone was 2.02 against 1.77 on 2011–2016; the gap is not significant but
  the value is uncertain within about 1.75–2.0 (test 8).
- All data are U.S.-listed ETFs and Cboe indices; the ETF volatility indices only approximate variance-swap strikes.

## Novelty (literature audit, this session, web search only; medium confidence)

- The ratio's distribution has been fitted for the S&P 500 alone (Dashti Moghaddam, Liu and Serota 2018–19).
- Average variance premia across assets are documented (Carr and Wu 2009; Heston and Todorov 2024).
- Pooling realized volatility across assets improves forecasts (Bollerslev, Hood, Huss and Pedersen 2018).
- No source found forecasts the tail of the ratio out of sample across asset classes, tests it as a short
  variance-swap risk limit, or uses it for short-history markets. Status: MEANINGFUL EXTENSION, not proven new.
  A full SSRN and journal search is needed before submission.

## Before submission

1. **Done: independent markets (E4, test 15).** VKOSPI and the Hang Seng VI could not be downloaded from public
   sources; adding them, and a longer Nikkei VI history, would strengthen claim 8.
2. A full literature search (SSRN, Journal of Derivatives, Journal of Risk, Review of Derivatives Research).
3. Check VIX-style indices against traded variance-swap strikes where a source exists.
4. Freeze the rule (1.8× at 95%, ES with a stress add-on) in a timestamped commit and score 2027 when it matures.
5. Independent replication by the co-author from the scripts here (all runs keep their manifests and seeds).

## Venue

A practitioner risk journal (*Journal of Risk*, *Journal of Derivatives*, *Risk.net Cutting Edge*), with an arXiv
q-fin.RM preprint first. A top finance journal would need the mechanism estimated rather than calibrated, and a proper treatment of the
cross-market dependence.
