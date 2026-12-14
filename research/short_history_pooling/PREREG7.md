# Test 7 (E1–E3 of PAPER_PROPOSAL.md): launch study, short variance-swap backtest, stronger tail baselines

Written 2026-12-14 after test 6 (`results/tune6_20261214T012050Z`) and before computing any statistic below.
Changes after the run go in "Deviations"; this design text is not edited.

## Common setup

- Data: `data_build/etf_panel.csv.gz` (Y = R/Q per market and origin), and implied variance log Q from
  `data_build/features.csv.gz` (same vintage, built by `build_features.py`).
- Targets: EWZ, EEM, EFA, FXI, GDX, GLD, USO, SLV, TLT. Pool for target m: S&P 500 plus the other eight,
  60-month window, matured observations only (s + 30 < t), MIN_OBS = 20, as in pilot.py.
- Scoring period: origins 2017-01-01 to 2025-12-31. Tail levels tau ∈ {0.90, 0.95}; the median is reported only.
- Loss: pinball loss of the quantile of Y.
- Joint uncertainty: circular block bootstrap on the shared calendar of 2017–2025 origins (block 126 sessions,
  1,999 draws, seed 20261222), the same resampled positions for every target, as in test 6.
  A statistic "G(A vs B)" is the mean over targets (and over both tail levels unless stated) of
  1 − loss(A)/loss(B), losses summed over that target's scored origins. Positive means A is better.

## Rules

| Rule | Definition |
|---|---|
| POOL | empirical quantile of pooled Y (S&P 500 + other eight targets), 60 months |
| SPX | empirical quantile of the S&P 500's Y, 60 months |
| LOCAL60, LOCAL12 | empirical quantile of the target's own Y, 60 or 12 months |
| CONST | q = c_tau, fixed: the pooled empirical quantile (S&P 500 + other eight) over all origins up to 2016-11-30 |
| EVT_LOCAL60 | generalised Pareto tail: u = 80th percentile of the target's own 60-month Y; GPD (location 0) fitted by maximum likelihood to Y − u above u; q = u + GPD quantile at (tau − 0.8)/0.2. Refitted on the first origin of each month and held within the month. Needs at least 30 excesses |
| EVT_POOL | the same fitted on the pooled 60-month Y |
| COND_POOL | state-conditional pool. Each observation s gets x_s = log Q_s − median of log Q over that market's 252 most recent sessions up to s (needs 252). Pool observations are split into terciles of x within the window; the forecast is the empirical quantile of pooled Y in the tercile containing the target's current x_t |

COND_POOL replaces the proposal's "filtered historical simulation": Y is already scaled by implied variance,
which is FHS's filtering step; the remaining state variable is how high implied variance is relative to its
own recent level.

## E1. Launch study

- Launch dates D: 1 January and 1 July, 2017-01-01 to 2024-07-01 (16 dates).
- History k ∈ {3, 6, 12, 24, 36} months: the target is treated as having its first observation at D − k months.
  For each origin t in [D, D + 12 months) the rule LOCAL_k uses the target's matured observations with
  s ≥ D − k months (an expanding window, k to k + 12 months long). Origins where LOCAL_k has fewer than 20
  observations are dropped for all rules at that launch.
- Compared: POOL, SPX, CONST against LOCAL_k, on the same origins. A date covered by two launches counts twice.
- Statistic: G1(k) = G(POOL vs LOCAL_k); per target G1_m(k).
- **Decision:**
  - PASS if, for every k ∈ {3, 6, 12}, the joint interval of G1(k) lies above zero and G1_m(k) > 0 in at least
    5 of 9 targets.
  - KILL if, for some k ∈ {3, 6, 12}, G1_m(k) ≤ 0 in 6 or more targets (the proposal's kill criterion).
  - INCONCLUSIVE otherwise.

## E2. Short variance-swap backtest (money terms)

A short 30-day variance swap struck at Q loses (Y − 1) per unit of strike. The rule's tau-quantile q gives the
tau-level VaR, q − 1.

- For each target and rule (POOL, SPX, LOCAL12, LOCAL60, CONST, EVT_POOL, COND_POOL), 2017–2025:
  - exceedance rate (Y > q); Kupiec and Christoffersen p-values on nonoverlapping origins (pilot.py's
    `nonoverlapping`);
  - mean and maximum overshoot Y/q − 1 on exceedances.
- **Risk-budget sizing:** position sized so the 95% VaR equals one unit of budget:
  P&L_t = (1 − Y_t) / max(q95_t − 1, 0.05), in budget units. On nonoverlapping origins report breach rate
  (P&L < −1), worst P&L, mean P&L and mean/sd.
- **Decision:**
  - KILL if POOL's 95% limit has Kupiec or Christoffersen p < 0.05 in 3 or more of 9 targets.
  - Otherwise PASS.
- Not blind: pilot 2 already reported POOL's coverage and these two tests with the same windows (1 of 9
  failing at 95%, TLT Christoffersen). The sizing and overshoot results are new.
- Not done: the proposal's check of VIX² against traded variance-swap strikes; no public source was found
  in the data already held.

## E3. Stronger tail baselines

- Challengers X ∈ {EVT_LOCAL60, EVT_POOL, COND_POOL, CONST} against POOL, 2017–2025, origins where all rules
  are defined. Statistic G3(X) = G(X vs POOL).
- **Decision:**
  - SWITCH if any challenger has G3 > +0.02 with its joint interval above zero: that method becomes the
    paper's rule.
  - POOL HOLDS if no challenger's interval lies above zero.
  - MIXED otherwise (a challenger is significantly better by less than 2%).
- Reported: per level, per target, and the median for EVT-free rules.

## Known limitations

- 2017–2025 has been used in pilots 2, 5 and test 6. Only the launch design, the sizing and the new rules are new.
- Launch windows overlap in calendar time and share the same shock episodes (2018, 2020, 2022).
- FXI, GDX and SLV have no index closes from early 2022 to September 2025; launches then contribute nothing.
- EVT refits monthly while the empirical rules update daily; this slightly disadvantages EVT.
- Overlapping 30-day outcomes are serially dependent; the GPD likelihood ignores this.

## Deviations

1. Before the only run, CONST's training set in `e123.py` was changed from observations matured by
   2016-11-30 to origins up to 2016-11-30, to match the text above. No statistic had been computed.
