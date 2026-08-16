# Reviewer Guide

## 30 Seconds

Read the README TL;DR and Version Map.

The core claim is not that this is a live-ready high-Sharpe strategy. The claim
is that this is a reproducible quant research and risk-engineering platform
that can diagnose weak results, block unsupported attribution, and document
production readiness boundaries.

## 5 Minutes

Read:

1. `docs/PROJECT_BRIEF.md`
2. `docs/v5_completion_handoff.md`
3. `docs/v5_portfolio_construction_roadmap.md`
4. `docs/factor_economic_intuition.md`
5. `docs/career/pure_qr_interview_drill.md`
6. `results/v4_walk_forward_selection_full/v4_walk_forward_selection_report.md`
7. `results/factor_ablation/factor_ablation_report.md`
8. `docs/fundamentals_contract.md`
9. `results/v4_launch_go_no_go.json`

The most important evidence:

| evidence | why it matters |
| --- | --- |
| v1 net Sharpe 0.39 and annual turnover 85.6x | Shows the project does not hide weak investable performance. |
| V5 selected net Sharpe 0.3245; low-turnover scenario 25.60x | Shows the completed explicit-cost experiment improves its own baseline but does not establish investability. |
| Market-cap contract, fail-closed attribution, and restored subset attribution | Prevents unsupported Barra-style attribution claims while documenting a 416-name no-fallback market-cap-ready attribution run. |
| V4 17/17 acceptance gates | Shows local engineering controls satisfy defined replay requirements. |
| V4 selected-parameter walk-forward 5/6 positive test windows | Adds OOS-style replay evidence while preserving weak-window caveats. |
| Optimizer-level `week_52_high` variants | Orthogonalization wins on V5 net Sharpe; dropping it with softer controls wins on turnover and drag. |
| Factor economic intuition | Explains why each factor should work, when it fails, and how signal conflict should be handled after costs. |
| Pure QR interview drill | Converts the factor intuition and V5 roadmap into red-team questions, whiteboard templates, and kill criteria. |
| Strict real-PB evidence BLOCKED | Confirms ingestion and validation code exists while real external PB delivery is still absent. |

## 15 Minutes

Read:

1. `docs/architecture.md`
2. `reports/pillar6_7_narrative_pivot.md`
3. `reports/pillar6_7_attribution_quarantine.md`
4. `reports/market_cap_attribution_restoration.md`
5. `docs/v4_launch_handoff.md`
6. `docs/career/interview_traps.md`

Then inspect the implementation entry points:

```powershell
python scripts\run_backtest.py --weights results\pillar5_artifacts\v3_weights.parquet --prices data\processed\prices.parquet --output results\backtest
python scripts\build_market_cap_panel.py --fundamentals data\processed\fundamentals.parquet --prices data\processed\prices.parquet --output data\processed\daily_fundamentals.parquet --report data\processed\daily_fundamentals_contract.json --input-format long --lag-days 45
python scripts\build_market_cap_ready_attribution_inputs.py
python scripts\run_v4_walk_forward_selection.py --v3-cache-dir results\pillar5_artifacts --output results\v4_walk_forward_selection_full --train-years 5 --test-years 1
python scripts\run_v5_portfolio_experiments.py --config config\v5_portfolio_experiments.yaml --output results\v5_portfolio_experiments
```

For Chinese interview prep, also read `docs/career/v5_interview_addendum_zh.md`.

## Do Not Over-Interpret

- Do not call the strategy live-ready.
- Do not call the quarantined equal-cap smoke attribution publishable Barra attribution.
- Do not describe the 416-name market-cap-ready attribution as full-universe attribution.
- Do not treat V4 acceptance gates as final alpha proof.
- Do not ignore the weak 2021 and near-flat 2024 selected-test windows.
- Do not treat synthetic borrow as real short-book readiness.

## Good Interview Summary

> I built a full-stack quant research platform, then used it to diagnose why
> the first strategy result was not investable. V4 adds engineering controls;
> V5 tests cost-aware construction on realized stock returns and reports a
> modest 0.3245 selected net Sharpe rather than overstating the result. The
> project restores no-fallback attribution for a market-cap-ready subset and
> keeps launch blocked until an attested real PB feed passes strict evidence.
