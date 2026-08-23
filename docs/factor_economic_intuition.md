# Factor Economic Intuition And Failure Modes

This note is for pure quant researcher interviews. It explains why each factor
could work, when it can fail, how the optimizer should handle signal conflict,
and why a final portfolio still needs to earn alpha after realistic costs.

The note should be read together with:

- `reports/institutional_validation.md`
- `results/factor_ablation/factor_ablation_report.md`
- `docs/v5_portfolio_construction_roadmap.md`

## Interview Positioning

The right framing is not:

> These are standard factors, so they should work.

The stronger framing is:

> I start from standard economic hypotheses, but I require sample evidence,
> orthogonality checks, cost-aware portfolio construction, and failure-mode
> analysis before I trust a factor in a portfolio.

That distinction matters. A factor can be intuitive in isolation and still
damage the final book if it overlaps with other signals, decays too quickly,
increases turnover, or only works before costs.

## Current Candidate Factors

The current Pillar 4 candidate configuration uses:

| Candidate alias | Source factor | Combination direction | Research interpretation |
| --- | --- | ---: | --- |
| `short_term_reversal` | `short_term_reversal` | +1 | Near-term mean reversion. |
| `idiosyncratic_vol_high_vol_premium` | `idiosyncratic_vol` | -1 | Sample evidence favors high-vol behavior rather than textbook low-vol. |
| `realized_vol_high_vol_premium` | `realized_vol` | -1 | Similar high-vol / risk-on transform. |
| `week_52_high_reversal` | `week_52_high` | -1 | Treated as reversal from crowded highs in this combination layer. |

The direction transform lives in the combination layer so the raw factor
definition remains economically interpretable. This is important for audit
discipline: the project does not rewrite the factor definition just because
the sample evidence points to a different sign.

## Factor-By-Factor Intuition

| Factor | Why it could work | When it can fail | Evidence to discuss |
| --- | --- | --- | --- |
| Short-term reversal | Short-horizon overreaction, liquidity provision, temporary price pressure, and delayed correction. | Can be overwhelmed by strong momentum regimes; can decay quickly; can be expensive if it requires high turnover. | Long-short Sharpe 0.4690; signal half-life about 10.6 days; IC strengthens at 5-21 day horizons. |
| Momentum 12-1 | Underreaction, slow information diffusion, earnings drift, and investor herding. | Can crash during sharp reversals; may be sector rotation rather than stock-specific alpha; can overlap with 52-week-high exposure. | 1-day IC 0.0124 with t-stat 2.74; high persistence with half-life about 124.8 days; orthogonalized IC retention 0.7829. |
| Week 52 high | Anchoring and trend continuation: stocks near prior highs may reflect strong sentiment and gradual information incorporation. | Can become crowded; may duplicate momentum; may reverse near stretched highs; current combination result weakens when included. | Dropping it improves no-cost combination Sharpe by 0.0666; rolling correlation with momentum averages 0.4916; orthogonalized IC retention only 0.1799. |
| Idiosyncratic volatility | Textbook low-vol anomaly can exist because constrained investors overpay for high-beta/high-vol names. | In growth-led or speculative regimes, high-vol names can outperform; shorting high-vol can be painful; factor can overlap with realized vol and beta. | Current direction is high-vol premium; long-short Sharpe magnitude is high but raw IC is weak; rolling correlation with realized vol averages 0.8913. |
| Realized volatility | Can proxy risk preference, uncertainty, and leverage constraints; low-vol or high-vol effects depend on regime. | Strong overlap with idiosyncratic vol; can become a risk-on/risk-off macro exposure rather than stock selection alpha. | High correlation with idiosyncratic vol; dropping realized vol improves no-cost combo Sharpe by 0.0420 in the current ablation. |
| Beta inverse | Defensive / low-beta anomaly may arise from leverage constraints and benchmarked investors overpaying for high beta. | Can fail in sharp risk-on markets; can become a hidden macro timing bet; may overlap with volatility factors. | Weak standalone 1-day IC; used more as a risk diagnostic than a core active signal in current candidate. |

## How To Explain `week_52_high`

`week_52_high` is the best example of research discipline in this project.

The intuition is reasonable: price near a 52-week high can signal persistent
trend, investor anchoring, and slow incorporation of good news. But the current
evidence says it is not helping this portfolio as configured:

- dropping `week_52_high` improves no-cost combination Sharpe from 0.7734 to
  0.8400, a +0.0666 change;
- it has meaningful overlap with momentum, with mean rolling correlation around
  0.4916;
- after orthogonalization, it retains only about 0.1799 of its raw IC;
- in the risk decomposition, its mean factor PnL is negative.

Interview answer:

> `week_52_high` looked intuitive, but the portfolio evidence was weak. I would
> not keep it just because it is a familiar trend signal. In V5 I would test
> keep, drop, half-weight, and orthogonalized versions inside the optimizer and
> judge it on net cost-aware performance.

## Signal Conflict

Signal conflict happens when factors recommend different trades for the same
stock or when two factors are economically similar but point in opposite
directions after transforms.

Examples in this project:

| Conflict | Why it matters | V5 response |
| --- | --- | --- |
| Momentum vs `week_52_high` | Both can encode trend, but the current `week_52_high` transform behaves more like reversal from stretched highs. | Orthogonalize `week_52_high` to momentum; compare keep/drop/down-weight. |
| Idiosyncratic vol vs realized vol | They are highly correlated, so both may be expressing the same volatility trade. | De-duplicate or penalize correlated exposures; test one-vol-factor variants. |
| Short-term reversal vs trend factors | Reversal and trend can naturally disagree over different horizons. | Allocate by signal half-life and rebalance cadence instead of equal daily pressure. |
| Risk control vs alpha score | Neutralization can remove unwanted exposures but can also remove true alpha. | Replace some hard constraints with softer exposure penalties and explicit risk budgets. |

The interview point is that the optimizer should not blindly average signals.
It should decide how much independent information each factor adds after
correlation, decay, cost, and risk constraints.

## Why Cost-Aware Alpha Matters

A factor is not useful just because it has positive no-cost IC or no-cost
long-short returns. The final question is:

> Does the factor improve the net portfolio after turnover, slippage, impact,
> borrow costs, and constraints?

The project's main diagnostic is exactly this gap:

| Diagnostic | Value |
| --- | ---: |
| Gross PnL sum | 1.055 |
| Net PnL sum | 0.595 |
| Implementation drag | 0.46 cumulative return points |
| v1 annual turnover | 85.6x |

That is why V5 focused on portfolio construction rather than adding more
factors. The completed experiment uses an optimizer objective that rewards
expected alpha only after trading and implementation costs:

```text
expected_alpha
- linear_trading_cost
- impact_cost
- turnover_penalty
- risk_penalty
- constraint_violation_penalty
```

## How The Optimizer Should Handle Factor Evidence

| Evidence | Optimizer implication |
| --- | --- |
| Strong IC but fast decay | Trade only when expected alpha exceeds cost; consider tighter holding-period logic. |
| Strong persistence but low short-horizon IC | Use slower rebalancing and lower turnover budget. |
| High factor correlation | Penalize duplicate exposures or orthogonalize before weighting. |
| Strong no-cost Sharpe but poor net contribution | Reduce weight unless turnover/cost changes rescue it. |
| Good full-sample evidence but weak OOS windows | Cap allocation and require walk-forward confirmation. |
| Useful signal but poor borrow feasibility | Treat it as research alpha, not live-ready short-book alpha. |

## Factor Failure Modes To Be Ready For

| Factor family | Failure mode | Interview explanation |
| --- | --- | --- |
| Reversal | Momentum regimes punish mean reversion; high turnover eats small edges. | Reversal needs cost-aware bands and position-change thresholds. |
| Momentum | Momentum crashes during sharp reversals; can hide sector bets. | Use sector diagnostics, regime splits, and drawdown-aware sizing. |
| 52-week high | Can duplicate momentum or become crowded near highs. | Require orthogonalized evidence and optimizer-level ablation. |
| Low-vol / beta | Can underperform in speculative risk-on markets. | Treat as regime-sensitive rather than universally defensive. |
| Volatility transforms | Can become macro risk-on exposure rather than stock alpha. | Separate stock-specific signal from risk-budget exposure. |
| Value / quality / size | Can be stale or incomplete if fundamentals coverage is weak. | Keep full-universe fundamentals-dependent claims coverage-gated. |

## Pure QR Interview Answers

### Why should short-term reversal work?

Short-term reversal can work because some price moves reflect temporary order
flow, liquidity shocks, and overreaction rather than permanent information. But
the edge is usually small and can be destroyed by turnover. In this project,
that is why reversal should be paired with no-trade bands and explicit cost
checks rather than daily aggressive rebalancing.

### Why should momentum work?

Momentum can work because markets underreact to information and investors
herd into winners gradually. But it can fail in abrupt regime reversals and can
accidentally become sector timing. The project checks this through sector
neutralization, IC decay, OOS windows, and factor correlation diagnostics.

### Why might a standard factor fail?

A standard factor can fail if the sample regime is unfavorable, the factor is
crowded, it overlaps with another signal, or its gross edge is smaller than its
trading cost. `week_52_high` is the current example: intuitive, but weak after
ablation and orthogonalization diagnostics.

### How do you know the final portfolio should earn alpha after costs?

I do not assume it. The project treats cost-after-alpha as the main research
question. V5 tested turnover penalties, no-trade bands, softer neutralization,
and transaction-cost-aware optimization. The highest-Sharpe scenario reached
0.3245 net Sharpe, while the lower-turnover scenario reduced implementation
drag to 0.3909. That tradeoff is useful research evidence, but the honest
conclusion remains that the signal is not yet proven investable.

### How should signal conflict be resolved?

First, measure it through factor correlations, PCA, and orthogonalized tests.
Second, avoid double-counting highly correlated factors. Third, let the
optimizer use cost-aware weights instead of equal weights. Finally, verify the
decision in OOS-style windows and through net portfolio contribution, not just
standalone IC.

## What Not To Overclaim

- Do not say a factor works because it is academically familiar.
- Do not say no-cost Sharpe proves investability.
- Do not say `week_52_high` should definitely be removed: V5 found that its
  orthogonalized form wins on Sharpe while dropping it wins on turnover and
  implementation drag.
- Do not say v4 gates prove live alpha.
- Do not say full 516-name fundamentals-dependent attribution is publishable
  before the market-cap coverage contract passes.

## Final Research Framing

> The project starts with economic hypotheses, but it does not stop there. It
> tests factor decay, significance, OOS behavior, orthogonality, risk exposure,
> feature importance, and capacity. V5 then tests whether those signals survive
> portfolio construction after realistic turnover and transaction costs. The
> result is a measured tradeoff, not an investability or live-readiness claim.
