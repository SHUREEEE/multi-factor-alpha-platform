# V5 Portfolio Construction Experiment Record

## Completion Status

The planned experiment is complete. The selected scenario is
`orthogonalized_week52_cost_aware` with 0.3245 net Sharpe, 2.77% net annual
return, -20.81% max drawdown, 38.48x annual turnover, and 0.5831 implementation
drag. The `drop_week52_low_turnover_soft_neutral` alternative records 25.60x
turnover and 0.3909 drag.

These metrics use realized stock returns and explicit cost proxies. They are
not directly comparable with the V4 replay acceptance Sharpe of 1.05 and do not
support investability or live-readiness language. Full artifacts and commands
are in `docs/v5_completion_handoff.md`.

## Purpose

V5 focused on the current binding constraint: the strategy loses too much
gross signal between alpha generation and net realized PnL.

The project should continue to avoid live-ready language. The right claim is
that V5 is a portfolio-construction research upgrade designed to test whether
the existing signal can survive realistic turnover, neutralization, capacity,
and transaction-cost constraints.

## Starting Evidence

| Diagnostic | Current evidence | Interpretation |
| --- | ---: | --- |
| Gross PnL sum | 1.055 | Some pre-cost signal exists. |
| Net PnL sum | 0.595 | Investable performance is much weaker. |
| Implementation drag | 0.46 cumulative return points | Construction and trading are the main leak. |
| v1 net Sharpe | 0.39 | The baseline strategy is not investable. |
| v1 annual turnover | 85.6x | Rebalancing is too aggressive for the signal strength. |
| v4 full-sample acceptance Sharpe | 1.05 | Engineering controls improve the candidate but do not prove live readiness. |
| v4 launch decision | BLOCKED | Real PB borrow feed is still missing. |

## Research Questions

1. How much turnover can be removed before alpha decay becomes worse than cost
   savings?
2. Which neutralization constraints are protecting risk, and which are
   neutralizing away useful alpha?
3. Should factor weights depend on signal half-life, regime, or recent factor
   conflict?
4. Does removing or down-weighting `week_52_high` improve the cost-aware
   optimizer, not just the no-cost combination layer?
5. Can the candidate keep acceptable drawdown, beta, sector, capacity, and
   borrow controls while improving net Sharpe?

## Workstream 1: Turnover-Aware Optimization

Add an explicit turnover penalty to the optimizer objective.

Target comparison:

| Variant | Purpose |
| --- | --- |
| Current v4 configuration | Baseline engineering candidate. |
| Mild turnover penalty | Check whether small friction reduces churn without muting signal. |
| Medium turnover penalty | Main candidate for reducing implementation drag. |
| High turnover penalty | Stress test for alpha decay and stale positions. |

Evidence to record:

- Net Sharpe, annual return, max drawdown, and annual turnover.
- Gross-to-net PnL gap.
- Average daily trade size and top turnover days.
- Sector, beta, capacity, and short-book constraint violations.

## Workstream 2: No-Trade Bands

Add a no-trade band so the book only trades when the target-weight difference
is economically meaningful.

The no-trade band should be tested independently from the turnover penalty and
then jointly with it. The goal is to distinguish two effects:

- reducing small noisy trades;
- preventing useful rebalancing after genuine signal changes.

Suggested variants:

| Variant | Purpose |
| --- | --- |
| 0 bps | Current behavior. |
| 5 bps | Remove tiny rebalance noise. |
| 10 bps | Main practical candidate. |
| 20 bps | Stress test for stale books. |

## Workstream 3: Softer Neutralization

The current research trail suggests that aggressive neutralization can protect
headline risk while also eroding alpha. V5 should compare hard constraints
against softer penalties.

Test cases:

| Neutralization mode | What to learn |
| --- | --- |
| Hard sector/beta constraints | Existing conservative baseline. |
| Soft sector penalties | Whether small residual sector bets contain signal. |
| Wider beta band | Whether beta control is too tight. |
| Exposure budget by regime | Whether risk control should adapt to market stress. |

The acceptance bar is not simply higher Sharpe. A softer book must also keep
risk exposures explainable and bounded.

## Workstream 4: Signal Decay And Holding Period

The optimizer should not treat every factor as if it decays at the same speed.

V5 should connect factor diagnostics to trading cadence:

| Factor family | Expected issue |
| --- | --- |
| Short-term reversal | Faster decay; needs careful cost control. |
| Momentum / 52-week high | Slower decay; may tolerate lower turnover. |
| Low-volatility variants | Regime-sensitive; may require conditional weighting. |

Deliverable:

- a factor half-life summary from IC decay;
- a recommended rebalance cadence or turnover budget by factor family;
- an optimizer setting that reflects those decay differences.

## Workstream 5: `week_52_high` Decision

The current ablation result is concrete: dropping `week_52_high` improves the
no-cost combination Sharpe by 0.07. V5 should turn that diagnostic into an
optimizer-level decision.

Required experiments:

| Experiment | Decision it supports |
| --- | --- |
| Keep `week_52_high` | Establish baseline. |
| Drop `week_52_high` | Test whether no-cost improvement survives costs. |
| Half-weight `week_52_high` | Test whether the issue is sizing, not sign. |
| Orthogonalize `week_52_high` to momentum | Check whether it duplicates or conflicts with trend exposure. |

Promotion rule:

`week_52_high` should remain in the candidate only if it improves net,
cost-aware portfolio performance or clearly improves risk diversification
without damaging implementation drag.

## Workstream 6: Transaction-Cost-Aware Objective

The final V5 candidate should optimize for expected net alpha, not raw predicted
alpha.

Minimum objective components:

```text
expected_alpha
- linear_trading_cost
- impact_cost
- turnover_penalty
- risk_penalty
- constraint_violation_penalty
```

This does not need to be a perfect production optimizer. It needs to make the
research question honest: does the signal still look useful after the costs the
portfolio actually creates?

## Acceptance Review

| Area | Observed outcome |
| --- | --- |
| Turnover | Selected 38.48x and low-turnover alternative 25.60x, both below v1's 85.6x. |
| Implementation drag | Selected 0.5831 does not beat v1's 0.46; low-turnover alternative reaches 0.3909. The tradeoff remains unresolved. |
| Net Sharpe | Selected 0.3245 improves the V5 explicit-cost baseline of 0.0263, but is not investability proof and is not directly comparable with V4 replay. |
| Drawdown | Selected -20.81%, versus V5 baseline -22.47% and historical v1 -26.19%. |
| Risk controls | Scenario acceptance checks for beta and sector exposure pass. |
| Factor discipline | Momentum-orthogonalized `week_52_high` wins on Sharpe; dropping it wins in the low-turnover construction. |
| Live readiness | Still blocked until an attested real PB feed passes freshness, schema, locate, and dry-run evidence. |

## Interview Framing

The best way to describe this roadmap is:

> The first version showed that the platform works, but the strategy was not
> investable after costs. In V5 I tested turnover penalties, no-trade bands,
> softer neutralization, explicit costs, and 52-week-high variants on realized
> returns. The best Sharpe and best implementation-drag scenarios differ, so I
> report that tradeoff and keep launch blocked until real borrow evidence passes.
