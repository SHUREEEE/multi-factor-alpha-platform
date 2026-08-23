# V5 Portfolio Construction Experiments

## Scope

- Uses realized stock `return_1d` with T+1 weight alignment.
- Includes linear trading cost, square-root impact proxy, and historical borrow-cost proxy.
- Compares keep/drop/half-weight/orthogonalized `week_52_high` variants.
- This is research evidence, not a live-readiness claim; real historical PB borrow is not available.

## Selected Candidate

- Scenario: `orthogonalized_week52_cost_aware`
- Net Sharpe: 0.3245
- Annual turnover: 38.48x
- Implementation drag: 0.5831
- Acceptance pass: `True`

## Comparison

| scenario | net_sharpe | net_annual_return | net_max_drawdown | annual_turnover_x | implementation_drag | average_abs_beta_exposure | average_max_sector_net | acceptance_pass |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| baseline_keep_week52 | 0.0263 | -0.0017 | -0.2247 | 45.3054 | 0.6735 | 0.0000 | 0.1170 | False |
| keep_week52_cost_aware | 0.2479 | 0.0206 | -0.2166 | 36.9222 | 0.5572 | 0.1079 | 0.1016 | True |
| drop_week52_cost_aware | 0.2508 | 0.0195 | -0.2475 | 38.2606 | 0.5799 | 0.1084 | 0.1026 | True |
| half_week52_cost_aware | 0.2779 | 0.0232 | -0.2431 | 37.6876 | 0.5708 | 0.1092 | 0.1023 | True |
| orthogonalized_week52_cost_aware | 0.3245 | 0.0277 | -0.2081 | 38.4813 | 0.5831 | 0.1050 | 0.1017 | True |
| drop_week52_low_turnover_soft_neutral | 0.2813 | 0.0203 | -0.2052 | 25.5992 | 0.3909 | 0.0612 | 0.1102 | True |

## Interpretation

The candidate is promoted only when net Sharpe, turnover, implementation drag, and drawdown preservation pass versus the baseline. A better no-cost result alone is insufficient.
