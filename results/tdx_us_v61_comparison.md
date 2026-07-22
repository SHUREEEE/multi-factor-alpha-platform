# TDX US V6.1 Turnover-Control Comparison

This experiment is independent from V5 and V6 result directories.

| Candidate | Turnover penalty | No-trade band | Net return | Net Sharpe | Max drawdown | Annual turnover |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| V6 core baseline | 4 | 5 bps | 28.55% | 0.64 | -12.45% | 12.76x |
| V6.1 balanced | 5 | 6.25 bps | 24.29% | 0.60 | -12.35% | 8.33x |
| V6.1 moderate | 6 | 7.5 bps | 22.34% | 0.60 | -10.26% | 4.42x |
| V6.1 over-penalized | 12 | 10 bps | 0.00% | 0.00 | 0.00% | 0.00x |

Decision: retain V6 core as the return/Sharpe candidate. The moderate V6.1
variant is a defensive alternative because it materially reduces drawdown and
turnover, but it does not dominate V6 core. Reject the balanced and
over-penalized variants.
