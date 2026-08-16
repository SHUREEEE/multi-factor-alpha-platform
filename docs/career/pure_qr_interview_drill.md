# Pure QR Interview Drill

This drill is for top quant researcher interviews. It assumes the interviewer
already understands the project and is now testing whether the candidate can
reason like a researcher rather than only describe a codebase.

Use this together with:

- `docs/factor_economic_intuition.md`
- `docs/v5_portfolio_construction_roadmap.md`
- `docs/interview_qa.md`

## Core Message

The project is strongest when framed as:

> I built a research platform and used it to diagnose why the first strategy
> was not investable. The next research question is whether the signals can
> survive portfolio construction, turnover, borrow, and realistic costs.

Do not drift into:

> I built a profitable live-ready strategy.

## 10 Red-Team Questions

| Question | What the interviewer is testing | Strong answer shape |
| --- | --- | --- |
| Why should short-term reversal work? | Economic intuition, not just factor naming. | Temporary price pressure, liquidity provision, and overreaction; then discuss decay and turnover risk. |
| Why should momentum work? | Ability to connect behavior to evidence. | Underreaction, slow diffusion, herding; then mention crashes, sector rotation, and OOS checks. |
| Why does `week_52_high` weaken the current combo? | Research discipline. | It is intuitive, but ablation and orthogonalization show weak incremental value; promote to V5 optimizer tests. |
| Why not keep all standard factors? | Parsimony and orthogonality. | Correlated factors double-count exposures and can increase turnover without independent alpha. |
| How do you resolve signal conflict? | Optimizer reasoning. | Measure correlation/PCA/orthogonal IC, de-duplicate, weight by cost-aware contribution, verify OOS. |
| Why is gross PnL not enough? | Investability. | Gross PnL is diagnostic; net PnL after cost, borrow, impact, and constraints is what matters. |
| Why is the full 516-name attribution blocked? | Data-contract discipline. | Market-cap coverage is incomplete, so the system fails closed rather than publishing misleading attribution. |
| What would make V5 successful? | Clear acceptance standards. | Lower turnover and gross-to-net drag while preserving drawdown, beta, sector, capacity, and borrow controls. |
| What would make you kill the strategy? | Research honesty. | If V5 cannot improve net results after costs without breaking risk constraints, the signal is not investable yet. |
| Why is v4 not live-ready? | Production maturity. | Real PB borrow feed, schema validation, freshness checks, and dry-run evidence are missing. |

## Whiteboard Answer Templates

### 1. Factor Intuition

Use this structure:

```text
Economic hypothesis -> expected horizon -> failure mode -> project evidence -> portfolio implication
```

Example:

> Short-term reversal can work because temporary order-flow shocks and
> overreaction can revert over days to weeks. It fails in strong trend regimes
> and can be eaten by turnover. In this project it has useful long-short
> evidence, and V5 trades it through no-trade bands and cost-aware thresholds.

### 2. Factor Failure

Use this structure:

```text
The factor can fail if the regime changes, the signal is crowded, it overlaps
with another factor, or implementation cost exceeds gross edge.
```

Example:

> `week_52_high` may capture trend or anchoring, but in this portfolio it
> overlaps with momentum and appears to weaken the no-cost combo. I would not
> delete it blindly; I would test keep/drop/down-weight/orthogonalize inside
> the V5 optimizer and judge net contribution after costs.

### 3. Signal Conflict

Use this structure:

```text
Detect -> explain -> constrain -> verify
```

Answer:

> I detect conflict through factor correlations, PCA, and orthogonalized IC. I
> explain whether the conflict is economic duplication or horizon mismatch. I
> constrain it through de-duplication, exposure penalties, or factor-specific
> turnover budgets. Then I verify by OOS windows and net portfolio contribution.

### 4. Cost-Aware Alpha

Use this structure:

```text
Gross signal is necessary but not sufficient.
Net alpha = expected alpha - transaction cost - impact - borrow - risk penalties.
```

Answer:

> The project already shows the danger: gross PnL is 1.055, net PnL is 0.595,
> so about 0.46 cumulative return points are lost in implementation. V5 is
> designed to test whether cost-aware construction can preserve enough signal
> to be investable.

## Drill Cards

### Card 1: Low Sharpe

Question:

> Your v1 Sharpe is only 0.39. Why is this a strong project?

Answer:

> Because the project does not hide that result. It uses the weak result to
> diagnose the system: turnover is too high, gross-to-net drag is large, and
> portfolio construction is the binding constraint. That is a better research
> story than optimizing until the backtest looks flattering.

### Card 2: 416 vs 516

Question:

> Why not use all 516 names for attribution?

Answer:

> Because the full universe lacks complete market-cap coverage. Publishing
> full-universe Barra-style attribution would create false precision. The
> system fails closed and only publishes no-fallback attribution for the
> 416-name market-cap-ready subset.

### Card 3: `week_52_high`

Question:

> Are you removing `week_52_high`?

Answer:

> Not automatically. The ablation says dropping it improves no-cost Sharpe by
> about 0.07, and orthogonalization suggests weak incremental signal. That is
> enough to promote it into V5 optimizer tests: keep, drop, half-weight, and
> orthogonalize to momentum, then evaluate net performance after costs.

### Card 4: Live Readiness

Question:

> If v4 passes 17/17 gates, why not launch?

Answer:

> Because replay acceptance gates are not the same as live short-book
> readiness. A long-short strategy needs a real PB borrow feed, schema
> validation, freshness monitoring, borrow availability, borrow cost, and
> dry-run evidence. Without that, the correct launch decision is blocked.

### Card 5: Kill Criteria

Question:

> What would make you abandon this strategy?

Answer:

> V5 reduced turnover and improved its explicit-cost baseline, but the selected
> net Sharpe is still only 0.3245 and the best-Sharpe scenario is not the
> lowest-drag scenario. I therefore do not call the signal investable. The
> platform is valuable because it made that decision evidence-based.

## Mistakes To Avoid

- Do not defend every factor just because it is standard.
- Do not say gross Sharpe or no-cost Sharpe proves investability.
- Do not treat v4 acceptance gates as live alpha proof.
- Do not describe 416-name attribution as full-universe attribution.
- Do not frame PB borrow feed as a minor operational detail.
- Do not say the next step is "add more factors" before fixing construction
  drag.

## One-Minute Pure QR Close

> The project starts from standard factor hypotheses, but it does not ask the
> interviewer to trust them by name. It tests decay, significance, OOS behavior,
> orthogonality, risk exposure, capacity, and costs. The main current finding
> is that implementation drag, not a missing headline metric, is the binding
> constraint. V5 completed cost-aware portfolio experiments with turnover
> penalties, no-trade bands, softer neutralization, factor-conflict handling,
> and optimizer-level `week_52_high` variants. The result improves the V5
> baseline but remains research evidence, while launch stays blocked on real PB
> data.
