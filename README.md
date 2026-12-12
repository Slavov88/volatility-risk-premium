# Volatility Risk Premium

The current preprint is **[Transferring an Option-Based Variance Forecast from the S&P 500 to Brazilian Equities](paper/transfer/main.pdf)**. The [replication and build guide](paper/transfer/README.md) includes the arXiv source package, the dated forecast comparisons and the contract evidence.

The [earlier U.S. reference study](paper/integration/README.md) and its original protocols and audit trail are preserved below.

## Authors

- Venelin Mirchev
- Aleksandar Slavov

## Research question

Is the excess of S&P 500 option-implied variance over subsequently realized variance statistically robust and economically explicable, or does it weaken after careful horizon matching, overlap-aware inference, out-of-sample forecasting, and regime analysis?

This is a financial-economics research project. It is not a trading strategy, a return-prediction competition, or an exercise with a pre-selected conclusion.

## Two-track design

- **Track A — theory and small-scale validation:** derive Black–Scholes, implement a European-option pricer and implied-volatility inversion, and validate them on a small set of quotes.
- **Track B — large-N empirical study:** acquire VIX and S&P 500 index data, construct forward realized-variance targets, estimate an ex-post variance-risk-premium proxy, use overlap-robust inference, and compare VIX with genuinely out-of-sample GARCH and naive forecasts.

VIX is a model-free index constructed from a strip of SPX option prices. It is not the Black–Scholes implied volatility of one option.

## Source of truth

The [H8 cash-yield sensitivity](docs/h8_cash_yield_sensitivity.md) and [economic attribution](docs/h8_economic_attribution.md) replay unchanged strategies with historically available initial-release Treasury quotes. Cash income changes return levels and some Sharpe rankings; it does not reverse CAGR ordering or rescue the combined H8 practical gate. [Execution and preservation](docs/h8_cash_execution.md) records the fixed design, source conventions and lossless caches. Status: **EXPLORATORY — PENDING INDEPENDENT COAUTHOR REVIEW**.

The completed [H6–H8 failure investigation](docs/quant_failure_mechanisms.md) uses only corrected v2 forecasts and unchanged strategies. It separates calibration/ranking, episode-sensitive forecast losses and exact portfolio accounting, with supporting and contradicting evidence. [Execution and verification](docs/quant_failure_progress.md) records provenance, full tables and tests. Status: **EXPLORATORY DIAGNOSTICS — PENDING INDEPENDENT COAUTHOR REVIEW**. One future hypothesis is proposed; it has not been executed.

Current H3/H4 evidence uses the [historical calendar correction](docs/h3_h4_calendar_correction.md), [corrected numerical results](docs/h3_h4_corrected_results.md), and [current versioned empirical summary](docs/empirical_results_summary_calendar_v1.md). Original 30-calendar-day GARCH-based comparisons are preserved historical artifacts, superseded for strict ex-ante forecasting. Fixed-21 numerical results are verified unchanged. H1/H2 and formal H5 regressions reproduce exactly; see the [impact/dependency record](docs/empirical_calendar_impact.md). Status: **CORRECTED / PROVISIONAL — PENDING INDEPENDENT COAUTHOR REVIEW**.

The authoritative pre-analysis specification is [`paper/method_protocol.md`](paper/method_protocol.md), version 1.1.0. It was substantively locked on 2026-08-26, amended on 2026-08-27 for end-of-sample target support, and refined on 2026-10-13 before any empirical VRP/forecast-ranking result to lock provenance, H3/H5 inference, calendar-versioning, and the post-2014 VIX methodology sensitivity. Earlier design drafts remain in Git history, while [`docs/methodology_decisions.md`](docs/methodology_decisions.md) and [`paper/protocol_deviations.md`](paper/protocol_deviations.md) preserve the audit trail. The Week 1 auditor's [`scope review`](docs/w1_09_scope_review.md) approves the bounded core and keeps stretch goals outside it until a separate extension gate is passed.

## Canonical empirical objects

| Symbol | Definition | Role |
|---|---|---|
| `IVOL_t` | `VIX_t / 100` | Annualized decimal implied volatility. |
| `IVAR_t` | `IVOL_t**2` | Annualized decimal implied variance. |
| `RVAR_t,30c` | `(365 / 30) * sum(r_d**2 for t < d <= t + 30 calendar days)` | **Primary** annualized forward realized variance. |
| `RVOL_t,30c` | `sqrt(RVAR_t,30c)` | Primary-horizon realized volatility. |
| `VRP_X_t` | `IVAR_t - RVAR_t,30c` | **Primary ex-post variance-risk-premium proxy.** |
| `VOLGAP_t` | `IVOL_t - RVOL_t,30c` | Secondary intuitive volatility gap. |
| `RVAR_t,21t` | `(252 / 21) * sum(next 21 trading-day squared returns)` | Mandatory horizon robustness target. |

The sign convention is always **implied minus realized**. The theoretical conditional object `E_t^Q[variance] - E_t^P[variance]` is not directly observed.

## Methodological invariants

1. A predictor formed at date `t` is compared only with returns realized strictly after `t`.
2. The primary target is the exact forward **30-calendar-day** interval because VIX is a constant 30-day measure.
3. The fixed **21-trading-day** target is mandatory robustness, not the primary estimand.
4. Rolling targets require HAC/Newey–West or deterministic non-overlapping inference.
5. VIX, GARCH, and naive forecasts use the same target, horizon, units, dates, and missing-value mask.
6. Internal volatility and variance units are decimal annualized quantities; percentage conversion is presentation only.
7. No empirical claim enters the paper until it is reproducibly generated and audited by the other coauthor.

## Current status

The repository contains a locked pre-analysis protocol, research-design documentation, literature and VIX notes, and a tested exact-index acquisition layer. No empirical VRP, forecast-ranking, or crisis result should be treated as established until the post-protocol pipeline is implemented and audited.

The Yahoo/FRED feasibility comparison identified several close discrepancies that must be investigated during cleaning, and the earlier Yahoo feasibility acquisition used a local TLS-verification workaround. The final core-data freeze must use verified TLS.

## Installation

Python 3.11 or newer is required. Confirmatory CI is pinned to Python 3.11 and the exact dependency set in `requirements-dev.lock`; changing that lock is a reviewed reproducibility event.

```bash
python -m venv .venv
python -m pip install pip==26.2.1
python -m pip install -r requirements-dev.lock
python -m pip install -e . --no-deps --no-build-isolation
```

## Reproduce the exact-index core acquisition

The **forecast-origin sample** is frozen through 2025-12-31. Forward targets for late-2025 origins require S&P 500 outcome data after that date: the 30-calendar-day target for 2025-12-31 extends through 2026-01-30, and the fixed 21-trading-day robustness target extends through 2026-02-02. Therefore the canonical S&P 500 acquisition deliberately includes target-support observations through 2026-02-02 using an exclusive 2026-02-03 end:

```bash
vrp-download-spx --start-date 1990-01-02 --end-exclusive 2026-02-03 --validate-fred
```

Observations after 2025-12-31 are **target-support outcomes only**. They must never be treated as new forecast origins, VIX predictors, training-period extensions, or separate 2026 confirmatory observations.

The command requests Yahoo Finance `^GSPC` with `auto_adjust=False`, rejects current-day bars, stores an immutable normalized acquisition snapshot, applies the production-quality gate, and records hashes and metadata. With `--validate-fred`, it also attempts the independent FRED close cross-check. FRED transport failure is recorded but does not invalidate an otherwise accepted Yahoo snapshot; malformed validation responses are distinguished from transport failures, and FRED never overwrites Yahoo.

A production-quality rejection preserves the immutable acquisition artifact and manifest but the CLI exits non-zero, so the snapshot cannot be mistaken for an accepted analysis input. After review, copy a sanitized provenance manifest into `data/manifests/`; raw provider files remain ignored by Git.

## Reproduce the VIX predictor acquisition

The predictor-origin sample ends on 2025-12-31, so the frozen Cboe VIX window is:

```bash
vrp-download-vix --start-date 1990-01-02 --end-exclusive 2026-01-01
```

The production VIX layer preserves the raw official Cboe history locally, writes a deterministic normalized frozen window, audits exact XNYS-session coverage and OHLC validity, and records the 2014-10-06 weekly-option methodology transition in the manifest. No VRP result is computed by acquisition.

### Legacy feasibility utility

The initial source-access utility remains for reproducibility only:

```bash
vrp-download-samples --start-date 2026-05-01 --end-date 2026-08-10
```

It includes an engineering-only SPY sample and a provisional Treasury source. SPY must never replace the S&P 500 price index in the core study.

Run tests with:

```bash
pytest
```

## Repository map

```text
data/raw/              Local immutable acquisition artifacts (ignored)
data/manifests/        Sanitized provenance manifests (tracked)
data/processed/        Reproducibly generated cleaned/analysis data (ignored except README)
docs/                  Research design, sources, methodology, and literature notes
paper/                 Locked protocol, regime definitions, deviations, manuscript
src/vrp/               Reusable research code
tests/                 Unit and integration tests
```

## Data and result provenance

Every production acquisition must record source URL, retrieval timestamp, request parameters, SHA-256 digest, schema, coverage, missingness, software version, validation results, and TLS/transport status. Restricted or redistributable-provider data remain local; compact sanitized manifests are committed so the provenance of local snapshots is independently auditable.


## Build the audited predictor-origin panel

Once both complete production data acquisitions have passed review, use
`vrp-build-verified-panel` with the exact SPX and Cboe VIX manifest
paths and `--raw-root data/raw`. It independently verifies hashes,
locked acquisition windows, XNYS-session completeness and source quality,
then produces an immutable processed origin panel and row-loss/provenance
manifest under `data/processed/`.

It rejects unverified acquisitions and **does not** compute realized variance,
VRP, GARCH fits, forecasts, or inferential results.

## Authorized interim data methodology — 2026-10-13

Both authors agree to the interim method **as reported by Aleksandar Slavov
on 2026-10-13**. See the dated amendment in `paper/protocol_deviations.md`.
It authorizes separate CLOSE validation and exactly one verified official XLS
insertion (1999-12-31, 24.64), preserving the strict rejected acquisition and
historical unapproved candidate. The other three missing origins stay excluded.
Yahoo remains canonical; seven alternate-close sensitivities are separately
registered; post-2003 starts 2004-01-01. Independent freeze acceptance remains
pending. Production targets/descriptions may proceed as **PROVISIONAL / NOT
INDEPENDENTLY ACCEPTED**; H1/H2 inference awaits that review. Cboe inquiry:
SENT — AWAITING CBOE RESPONSE, as reported by the author.

The authorized interim panel and six forward targets have now actually been
built and audited, with two identical executions. Coverage 9064/9067; all six
target series complete at every eligible origin. See
`docs/production_data_freeze_report.md` and RUN-007/008 for exact commands,
source/derived hashes, provisional descriptions and independent-review needs.
Provider prices remain local. The isolated XLS parser is reused from
`outputs/archive_inspection` (xlrd==2.0.2); install this into an isolated
inspection directory if reproducing on another machine. The locked empirical
dependencies are unchanged.

## Latest: full provisional H1-H5 execution

Aleksandar explicitly authorized statistical execution before independent
freeze review on 2026-10-13; the earlier operational wait is superseded for
this separate provisional pathway. All five hypotheses and mandatory
robustness analyses have executed. See docs/empirical_results_summary.md
and docs/h1_results.md through h5_results.md. Original data/gates remain
unchanged. Every result is PROVISIONAL - PENDING INDEPENDENT COAUTHOR REVIEW.
No manuscript conclusions or independent acceptance inferred.
