# Multi-Factor Alpha Research & Risk Engineering Platform

[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](requirements.txt)
[![Tests](https://img.shields.io/badge/tests-291%20passing-brightgreen)](#quick-start)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Status](https://img.shields.io/badge/status-research%20complete%2C%20live%20blocked-yellow)](results/v4_launch_go_no_go.json)

## TL;DR

This is an end-to-end US equity multi-factor research and risk-engineering
platform covering 2014 to 2024. It spans universe construction, data cleaning,
factor research, alpha combination, portfolio construction, T+1 backtesting,
risk attribution, acceptance gates, and launch-readiness controls.

The project is intentionally not positioned as a finished live alpha product.
Its contribution is a reproducible system that can separate gross signal from
implementation drag, block unsupported attribution claims, and show what must
be fixed before a strategy deserves production language.

The current best research candidate is V6.5, a TDX-derived US-equity
low-volatility strategy. V5 remains an important cost-aware diagnostic
milestone, but it is not the final winning version.

For a short reviewer-oriented summary, see
[`docs/PROJECT_BRIEF.md`](docs/PROJECT_BRIEF.md). For a guided review path,
see [`docs/REVIEWER_GUIDE.md`](docs/REVIEWER_GUIDE.md).

For current task state, governance rules, and claim boundaries, read
[`STATE.md`](STATE.md) and
[`docs/loop_engineering_governance.md`](docs/loop_engineering_governance.md).

## How to Read This Repo (5-Minute Tour)

1. Start with this README's "Headline Results" to understand what v1 actually
   delivers.
2. Read `docs/architecture.md` to understand the seven-pillar platform.
3. Read `reports/pillar6_7_narrative_pivot.md` for the honest v1 framing.
4. Read `docs/interview_qa.md` for deep-dive answers.
5. Read `docs/v6_tdx_us_research_summary.md` for the current V6.5 research
   candidate and its V6.2/V6.5 sample-window comparison.
6. Read `docs/v5_completion_handoff.md` for the completed V5 experiment and
   strict real-PB handoff, then use `docs/v5_portfolio_construction_roadmap.md`
   for the earlier cost-aware diagnostic rationale.
7. Read `STATE.md` and `docs/loop_engineering_governance.md` for the current
   status, authorization boundaries, and release gates.
8. Read `docs/factor_economic_intuition.md` for pure QR factor intuition and
   failure modes.
9. Use `docs/career/pure_qr_interview_drill.md` for red-team interview
   practice.
10. Run the Quick Start to reproduce the local artifacts.

## Version Map

| Track | Purpose | Status | Key Evidence |
| --- | --- | --- | --- |
| v1 research platform | Establish the full seven-pillar research pipeline and diagnose the first strategy result. | Research complete; weak net strategy by design. | `results/backtest/metrics.json`, `reports/pillar6_7_narrative_pivot.md` |
| v2 institutional validation pack | Add institutional-style factor diagnostics, OOS validation, regime splits, factor interaction, and capacity evidence. | Implemented as a reproducible validation pack; not a live-readiness claim. | `config/institutional_validation.yaml`, `scripts/run_institutional_validation.py` |
| v4 engineering candidate | Add turnover-aware construction, risk controls, acceptance gates, replay, and launch guardrails. | Engineering-ready locally; live launch blocked on real PB borrow feed. | `reports/v4_acceptance_gate.md`, `docs/v4_launch_handoff.md`, `results/v4_launch_go_no_go.json` |
| v5 cost-aware portfolio experiments | Test turnover penalties, no-trade bands, softer neutralization, explicit costs, and `week_52_high` variants on realized stock returns. | Full 2014-2024 experiment complete; research candidate selected, but not investable or live-ready proof. | `docs/v5_completion_handoff.md`, `results/v5_portfolio_experiments/v5_experiment_report.md` |
| v6.5 TDX US research candidate | Replace the fixed universe with a TDX-derived liquid US universe and retain only the two positive low-volatility sleeves after V6 factor diagnosis. | Current best research candidate; not live-ready. | `docs/v6_tdx_us_research_summary.md`, `results/v6_tdx_us_summary.csv`, `results/v6_tdx_us_oos_summary.csv` |
| Loop Engineering governance | Keep research, validation, integration, publication, and live-trading authority as separate gates. | Adopted as a project-specific baseline; independent semantic review still open. | `STATE.md`, `docs/loop_engineering_governance.md`, `docs/governance_self_audit_2026-08-16.md` |
| Factor economic intuition | Explain why factors should work, when they fail, how signal conflict is handled, and why alpha must survive costs. | Interview prep for pure QR roles. | `docs/factor_economic_intuition.md` |
| Public portfolio package | Present the project honestly for interview/review use. | Resume-ready; GitHub release checklist documented. | `docs/PROJECT_BRIEF.md`, `docs/REVIEWER_GUIDE.md`, `docs/career/` |

## Visual Overview

![Seven-pillar research and risk engineering flow](docs/images/research_pipeline.svg)

![Gross vs net PnL diagnostic](./docs/images/gross_vs_net_pnl.png)

The chart uses the realized net NAV artifact and the published gross terminal
diagnostic. The gross line is a terminal diagnostic bridge, not a daily gross
NAV series; it is included to make the implementation drag visible without
overstating the available artifact.

## Headline Results (Honest)

### V6.5 TDX US Research Candidate

| Metric | Value | Source |
| --- | ---: | --- |
| Core universe | 2,214 stocks | `results/tdx_us_v6_core/universe.csv` |
| Full-sample window | 2022-09-26 to 2026-07-17 | `docs/v6_tdx_us_research_summary.md` |
| Net total return | 41.95% | `results/v6_tdx_us_summary.csv` |
| Net annual return | 9.68% | `results/v6_tdx_us_summary.csv` |
| Net Sharpe | 0.91 | `results/v6_tdx_us_summary.csv` |
| Max drawdown | -11.31% | `results/v6_tdx_us_summary.csv` |
| Annual turnover | 7.50x | `results/v6_tdx_us_summary.csv` |
| Fixed-window stitched return | 31.62% versus V6.2 at 18.51% | `results/v6_tdx_us_oos_summary.csv` |
| 2026 YTD fixed-window return | -0.45% | `results/v6_tdx_us_oos_summary.csv` |

V6.5 is the current best research candidate. The key improvement was not a
new market-timing overlay; V6.3 and V6.4 regime gates were rejected. The
successful change was to remove the short-term reversal and orthogonalized
52-week-high sleeves after 2026 factor diagnostics showed that both were
negative and high-turnover. V6.5 keeps the realized-volatility and
idiosyncratic-volatility sleeves, which materially improved the full sample
and all tested annual windows.

This is still a research candidate, not a live or investable strategy. The
remaining blockers include verified adjusted or total-return prices,
point-in-time universe membership, historical security-level borrow
availability, wider untouched forward data, and paper trading under executable
order constraints.

### v1 Research Result

| Metric | Value | Source |
| --- | ---: | --- |
| Net Sharpe | 0.39 | `results/backtest/metrics.json` |
| Gross Sharpe | 0.69 | gross price-return PnL diagnostic |
| Annual Return (net) | 4.54% | `results/backtest/metrics.json` |
| Max Drawdown | -26.19% | `results/backtest/metrics.json` |
| Annual Turnover | 85.6x/year | `results/backtest/metrics.json` |
| Implementation Drag | 0.46 | gross PnL minus net PnL |
| Pure Alpha (Barra-style attribution) | Restored for 416-name market-cap-ready subset; full 516-name universe still records coverage gap. | `reports/market_cap_attribution_restoration.md` |

The v1 result is intentionally presented as a weak strategy with a strong
diagnostic trail. Net Sharpe is below the sanity range, turnover is too high,
and full-universe risk attribution remains blocked until a complete historical
market-cap panel is available. A real-market-cap attribution path has been
restored for a 416-name market-cap-ready subset; see
`reports/market_cap_attribution_restoration.md`.

### v4 Engineering Candidate

| Metric / Gate | Value | Source |
| --- | ---: | --- |
| Acceptance gates | 17 PASS / 0 PARTIAL / 0 FAIL | `reports/v4_acceptance_gate.md` |
| Full-sample acceptance Sharpe | 1.05 | `reports/v4_acceptance_gate.md` |
| 2022 shock Sharpe | 1.14 | `reports/v4_acceptance_gate.md` |
| Launch go/no-go | BLOCKED | `results/v4_launch_go_no_go.json` |
| P0 blocker | PB borrow real feed | `reports/v4_live_readiness_checklist.md` |
| Time-split test windows | 6 / 6 positive Sharpe; weakest 2024 Sharpe 0.05 | `results/v4_walk_forward/walk_forward_report.md` |
| Parameter-selected walk-forward | 5 / 6 positive test Sharpe; weakest 2021 Sharpe -0.04 | `results/v4_walk_forward_selection_full/v4_walk_forward_selection_report.md` |
| Factor ablation | Dropping `week_52_high` improves no-cost combo Sharpe by 0.07 | `results/factor_ablation/factor_ablation_report.md` |

The v4 layer is a production-engineering candidate, not a live-readiness claim.
It demonstrates acceptance gates, risk controls, replay manifests, data
integrity checks, kill-switch procedures, and PB borrow-feed boundaries. The
current launch guard remains blocked until a real PB borrow feed is delivered,
validated, and passed through the dry-run evidence bundle.

### v5 Cost-Aware Research Experiment

| Metric | Selected candidate | Low-turnover alternative |
| --- | ---: | ---: |
| Scenario | `orthogonalized_week52_cost_aware` | `drop_week52_low_turnover_soft_neutral` |
| Net Sharpe | 0.3245 | 0.2813 |
| Net annual return | 2.77% | 2.03% |
| Max drawdown | -20.81% | -20.52% |
| Annual turnover | 38.48x | 25.60x |
| Implementation drag | 0.5831 | 0.3909 |

V5 uses realized stock `return_1d`, T+1 weight alignment, linear transaction
costs, a square-root liquidity-impact proxy, and a historical borrow-cost
proxy. The selected scenario has the highest net Sharpe among the passing V5
scenarios; the low-turnover alternative produces the stronger turnover and
implementation-drag reduction. This is evidence that construction choices
matter, not evidence that the strategy is investable.

The V5 net Sharpe of 0.3245 is not directly comparable with the V4 acceptance
Sharpe of 1.05. V5 is a realized-stock-return, explicit-cost research path;
V4 is a separate replay and engineering-acceptance path. See
`docs/v5_completion_handoff.md` for the full result and reproducibility notes.

## Key Findings

1. Implementation drag is the binding constraint. Gross PnL sums to 1.055,
   while net PnL sums to 0.595, so about 0.46 cumulative return points are lost
   in the portfolio construction and trading layer.
2. Attribution-driven self-criticism shows that factor exposure, not portfolio
   construction, drives the remaining return. The equal-market-cap smoke test
   indicates negative pure alpha after costs, so the value-add is not where v1
   initially expected it to be.
3. Fail-closed reporting prevented publishing a misleading Barra attribution.
   When market-cap data is missing, `scripts/run_attribution.py` refuses to run
   by default instead of silently falling back to equal weights.

## Architecture: 7 Pillars

| Pillar | Topic | Status |
| --- | --- | --- |
| 1 | Universe Construction | DONE |
| 2 | Data Engineering | DONE |
| 3 | Factor Library | DONE |
| 4 | Alpha Combination | DONE |
| 5 | Portfolio Construction | DONE |
| 6 | Backtest Engine | DONE (self-critical result) |
| 7 | Risk Model & Attribution | DONE; full-universe attribution remains coverage-gated, market-cap-ready subset restored |

**Pillar 1: Universe Construction**  
Defines the US equity research universe and supporting metadata used throughout
the pipeline. The goal is a stable, reproducible investable universe rather
than an unexamined symbol list.

**Pillar 2: Data Engineering**  
Builds cleaned price, fundamentals, and classification inputs. The current
workspace has usable price data and SEC shares-outstanding coverage sufficient
for a 416-name market-cap-ready attribution subset. The full 516-name universe
still remains coverage-gated until a more complete historical fundamentals
vendor is added.

**Pillar 3: Factor Library**  
Implements price, value, quality, low-volatility, and size factor modules with
point-in-time and look-ahead protections where the required data exists.

**Pillar 4: Alpha Combination**  
Combines the active price factors into candidate alpha scores and records
research-approved direction transforms separately from raw factor definitions.

**Pillar 5: Portfolio Construction**  
Transforms alpha scores into long-short weights with neutralization,
implementation, capacity, cost, and risk controls. v1's main weakness is that
this layer trades too aggressively and loses too much gross signal.

**Pillar 6: Backtest Engine**  
Runs a shifted T+1 vectorized backtest, writes net PnL/NAV/trade artifacts, and
reports the current weak-but-real net metrics.

**Pillar 7: Risk Model & Attribution**  
Implements Barra-style cross-sectional factor attribution and tearsheet
generation. It fails closed without a positive market-cap panel. The old
equal-fallback attribution remains quarantined, while a real-market-cap
attribution run is restored for the 416-name market-cap-ready subset.

See `docs/architecture.md` for a more detailed narrative walkthrough.

## What This Project Demonstrates

- Research pipeline: universe -> data -> factors -> alpha -> portfolio ->
  backtest -> attribution.
- Engineering discipline: ADR-driven changes, PIT audit, source-of-truth cache
  reconciliation, kill switch runbook, and pre-launch acceptance gates.
- Attribution discipline: gross/net separation, Barra-style WLS design,
  fail-closed reporting when required inputs are absent, and a restored
  no-fallback market-cap-ready attribution subset.
- Research honesty: quarantine documentation, narrative pivot record, and a
  completed V5 cost-aware experiment whose weaker realized metrics are reported
  instead of replaced by a fabricated hero metric.

Interview preparation notes are in `docs/interview_qa.md`, with pure QR factor notes at `docs/factor_economic_intuition.md`, red-team drill cards at `docs/career/pure_qr_interview_drill.md`, and a Chinese V5 addendum at `docs/career/v5_interview_addendum_zh.md`.

## v2 Institutional Validation Pack

The v2 validation pack upgrades the research evidence layer without claiming
that the strategy is production-ready. It adds multi-horizon IC decay, HAC
significance tests, FDR-adjusted p-values, factor turnover, full quantile
portfolio return artifacts, quantile regime diagnostics, return-stream and
train-locked factor out-of-sample windows, factor correlation/PCA diagnostics,
rolling factor correlations, orthogonalized factor tests, exposure/risk
decomposition, feature-importance ranking, and capacity/impact scenarios.

Run it with:

```powershell
python scripts\run_institutional_validation.py --config config\institutional_validation.yaml
```

Primary outputs are written under `results/institutional_validation/`, with the
human-readable report at `reports/institutional_validation.md`. Key artifacts
include `factor_validation_summary.csv`, `quantile_portfolio_returns.csv`,
`locked_factor_oos_windows.csv`, `orthogonalized_factor_diagnostics.csv`,
`rolling_factor_correlations.csv`, `factor_exposure_timeseries.csv`,
`risk_decomposition_summary.csv`, `feature_importance.csv`, and
`capacity_impact_grid.csv`. The price-only path is the default, and
fundamentals-dependent attribution remains fail-closed when market-cap/fundamental
data is missing.

## Market-Cap Attribution Restoration

The project now includes a publishable attribution path that restores real
market-cap inputs without disabling fail-closed controls:

```powershell
python scripts\download_sec_shares_outstanding.py --tickers data\processed\prices.parquet
python scripts\build_market_cap_panel.py --fundamentals data\raw\sec_shares_outstanding.parquet --prices data\processed\prices.parquet --output data\processed\daily_fundamentals.parquet --report data\processed\daily_fundamentals_contract.json --input-format long --lag-days 45
python scripts\build_market_cap_ready_attribution_inputs.py
python scripts\run_attribution.py --backtest-dir results\market_cap_ready_attribution\backtest --weights results\market_cap_ready_attribution\weights.parquet --factor-data results\market_cap_ready_attribution\factors.parquet --returns results\market_cap_ready_attribution\prices.parquet --market-caps results\market_cap_ready_attribution\daily_fundamentals.parquet --market-cap-contract results\market_cap_ready_attribution\daily_fundamentals_contract.json --output results\market_cap_ready_attribution\strategy_reports
```

The full 516-name research universe still records the raw SEC coverage gap, but
the market-cap-ready attribution subset contains 416 tickers with 100% positive
daily market-cap coverage from 2014-01-02 to 2024-12-31. The attribution run
uses the real `market_cap` column and does not use equal-market-cap fallback.

## Roadmap

Completed v2 upgrades:

1. Restored real SEC shares-outstanding inputs and daily `market_cap` artifacts.
2. Reran sqrt(market_cap) WLS attribution without equal-cap fallback on the
   416-name market-cap-ready subset.
3. Extended the v2 validation pack with institutional factor diagnostics,
   train-locked OOS validation, regime analysis, factor interaction, exposure,
   capacity, risk, and feature-importance artifacts.

Completed V5 upgrades:

1. Ran the 2014-2024 cost-aware portfolio experiment with turnover penalties,
   no-trade bands, softer neutralization, T+1 alignment, and explicit cost
   proxies.
2. Promoted the `week_52_high` ablation into the optimizer loop through keep,
   drop, half-weight, and momentum-orthogonalized variants.
3. Implemented vendor-column PB ingestion, unit normalization, source and
   canonical hashes, real-source attestation, and strict launch evidence.

Remaining priority order:

1. Deliver a genuine PB/vendor borrow file, attest its source, and rerun the
   strict PB-gated launch workflow. Live launch remains `BLOCKED` until that
   external evidence produces `READY`.
2. Investigate why the highest-Sharpe V5 candidate still has 0.5831
   implementation drag, and evaluate the 25.60x-turnover alternative as a more
   conservative construction choice.
3. Add a more complete historical fundamentals vendor to lift the full
   516-name universe above the 95% daily market-cap coverage contract. Until
   then, publishable no-fallback Barra-style attribution should remain limited
   to the 416-name market-cap-ready subset.
4. Test regime-aware factor weighting, especially around low-volatility,
   reversal, and 52-week-high exposure.
5. Extend signal-decay-aware holding-period tests beyond the current static V5
   scenario grid.

## Quick Start

Create an environment and install the public-repo dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Use the existing local artifacts to reproduce the v1 backtest:

```powershell
python scripts\run_backtest.py --weights results\pillar5_artifacts\v3_weights.parquet --prices data\processed\prices.parquet --output results\backtest
```

The attribution command is expected to fail closed in the current workspace
unless `data/processed/daily_fundamentals.parquet` contains a valid positive
`market_cap` panel and `data/processed/daily_fundamentals_contract.json`
reports a passing contract:

```powershell
python scripts\run_attribution.py
```

Expected failure:

```text
ValueError: No usable market_cap panel found. Barra-style attribution requires positive market caps for sqrt(market_cap) WLS weights.
```

To rebuild the daily market-cap panel after restoring real shares outstanding:

```powershell
python scripts\build_market_cap_panel.py --fundamentals data\processed\fundamentals.parquet --prices data\processed\prices.parquet --output data\processed\daily_fundamentals.parquet --report data\processed\daily_fundamentals_contract.json --input-format long --lag-days 45
```

For the external fundamentals CSV import workflow, see
`docs/fundamentals_ingestion_guide.md`.

For a smoke test only, the old equal-market-cap path can be run explicitly into
a separate folder:

```powershell
python scripts\run_attribution.py --allow-equal-market-cap-fallback --output results\strategy_reports_smoke
```

Run the focused validation suite:

```powershell
python -m pytest tests/test_attribution.py tests/test_run_attribution_market_caps.py tests/test_backtest_pnl.py tests/test_run_backtest_smoke.py tests/test_tearsheet_smoke.py tests/test_risk_model.py
```

Generate a time-split validation report for the v4 replay return stream:

```powershell
python scripts\run_walk_forward_validation.py --returns results\v4_e1_replay\v4_returns_panel.parquet --return-column daily_return_bps --output results\v4_walk_forward --train-years 5 --test-years 1
```

This is a rolling train/test time-split diagnostic for an already-built return
stream. It is useful for detecting full-sample dependence, but it should not be
described as a full retraining walk-forward study.

Generate a parameter-selection walk-forward report for the v4 replay scaffold:

```powershell
python scripts\run_v4_walk_forward_selection.py --v3-cache-dir results\pillar5_artifacts --output results\v4_walk_forward_selection_full --train-years 5 --test-years 1
```

This selects v4 parameters on each train window and evaluates only the selected
configuration on the next test year. It is stronger than a fixed return-stream
split, but it is still replay-scaffold evidence rather than live alpha proof.

Run the Pillar 4 leave-one-out factor ablation:

```powershell
python scripts\run_factor_ablation.py --config config\pillar4_candidate_factors.yaml --portfolio baseline_4f_equal_weight --output results\factor_ablation
```

This is a no-cost combination-layer diagnostic. Dropping `week_52_high`
improves Sharpe from 0.77 to 0.84 and motivated the completed V5 optimizer
experiments. In V5, the orthogonalized variant has the highest net Sharpe,
while dropping it in the softer low-turnover construction produces the lowest
turnover and implementation drag.

For public release, large binary panels and generated images are intentionally
excluded from normal Git tracking. See `docs/data_policy.md` for the data and
artifact strategy.

## Tech Stack

Python 3.x, pandas, numpy, cvxpy (optional), statsmodels, matplotlib, pytest.

## Extended: Production Engineering Layer

This project also includes a production-grade risk engineering scaffold built
on top of Pillar 5 portfolio construction. It demonstrates:

- ADR-driven design change control (3 ADRs)
- Point-in-time data audit framework
- Source-of-truth cache reconciliation
- Pre-launch acceptance gates
- Operator runbooks, including kill switch and PB borrow feed contracts

See `docs/extended/README.md` for details. This layer is supplementary to the
core strategy pipeline.

## Repository Layout

```text
.
|-- config/              # Research and pipeline configuration
|-- data/                # Local data workspace
|-- docs/                # Project documentation
|   |-- adr/             # Architecture decision records
|   `-- extended/        # Supplementary production-engineering layer
|-- reports/             # Generated research and engineering reports
|-- results/             # Generated artifacts and outputs
|-- scripts/             # Reproducible command-line workflows
|-- src/                 # Core strategy implementation
|   |-- backtest/        # Pillar 6 T+1 backtest engine
|   |-- combination/     # Pillar 4 alpha combination
|   |-- data/            # Pillars 1-2 universe and data modules
|   |-- factors/         # Pillar 3 factor library
|   |-- portfolio/       # Pillar 5 portfolio construction and risk controls
|   |-- reporting/       # Tearsheet and reporting utilities
|   |-- research/        # Factor research diagnostics
|   `-- risk/            # Pillar 7 risk model and attribution
`-- tests/               # Automated tests
```
