# V6 TDX US Equity Research Summary

## Executive Summary

V6 extends the platform from the original fixed US-equity universe to a local
TDX-derived universe and then improves the strategy through explicit,
independently stored experiments. The strongest current research candidate is
V6.5, a two-sleeve low-volatility strategy on a 2,214-stock liquid core
universe.

V6.5 records 41.95% net full-sample return, 9.68% net annual return, 0.91 net
Sharpe, -11.31% max drawdown, and 7.50x annual turnover from 2022-09-26 through
2026-07-17. In fixed annual test windows, its stitched return is 31.62%, versus
18.51% for V6.2. V6.5 improves every tested window, but 2026 YTD remains
slightly negative at -0.45%, so the strategy is not described as live-ready.

## Data And Universe

- Source: local TDX installation under `F:\programs\new_tdx`.
- US daily bars: `vipdoc\ds\lday`.
- Latest tested date: 2026-07-17.
- TDX `.day` US prices are raw closes rather than a verified total-return
  adjusted series. Split-sized moves above 35% are masked, but dividends and
  smaller corporate actions remain a limitation.
- The initial TDX universe uses non-ETF TDX blocks and excludes explicit ETF
  blocks, short histories, stale securities, prices below $1, and securities
  below $1 million median 20-day dollar volume.
- The V6 core universe raises the requirements to at least 500 daily bars and
  $10 million median 20-day dollar volume.

Universe progression:

| Stage | Stocks | Purpose |
| --- | ---: | --- |
| Original project universe | 514 loaded | Fixed large-cap comparison baseline |
| TDX full filtered universe | 2,962 | Broader vendor-derived tradable universe |
| V6 core universe | 2,214 | Better history and liquidity quality |

## Version History

| Version | Main change | Net return | Net Sharpe | Max drawdown | Annual turnover | Decision |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| V6 core | 500-bar and $10m liquidity screen | 28.55% | 0.64 | -12.45% | 12.76x | Baseline |
| V6.1 balanced | Stronger turnover control | 24.29% | 0.60 | -12.35% | 8.33x | Reject |
| V6.1 moderate | Defensive turnover control | 22.34% | 0.60 | -10.26% | 4.42x | Defensive alternative only |
| V6.2 | Daily reversal; five-day slow-factor refresh | 29.46% | 0.66 | -11.98% | 12.34x | Accepted over V6 core |
| V6.3 | Binary market regime gate | 24.02% | 0.63 | -12.22% | 20.23x | Reject |
| V6.4 | Persistent, smoothed regime gate | 23.22% | 0.59 | -13.60% | 12.90x | Reject |
| V6.5 | Remove reversal and 52-week-high sleeves | 41.95% | 0.91 | -11.31% | 7.50x | Current candidate |

All results include the existing linear-cost, impact-cost, and borrow-cost
proxies. Each experiment is stored in its own directory and does not overwrite
prior versions.

## Why V6.5 Changed The Factors

The 2026 factor-sleeve diagnostic isolated the source of V6.2 weakness:

| Factor sleeve | 2026 net return | Net Sharpe | Annual turnover |
| --- | ---: | ---: | ---: |
| Realized volatility | 8.93% | 0.59 | 8.78x |
| Idiosyncratic volatility | 7.17% | 0.54 | 10.66x |
| Short-term reversal | -9.17% | -0.52 | 92.27x |
| Orthogonalized 52-week high | -10.00% | -0.57 | 30.76x |

V6.3 and V6.4 attempted to solve the weakness with market-level risk gates.
Both failed because they changed exposure without removing the underlying
negative factor sleeves. V6.5 instead removes short-term reversal and
orthogonalized 52-week high, retaining only the two positive low-volatility
sleeves with five-trading-day refreshes.

## Out-Of-Sample Comparison

The annual windows use fixed strategy parameters. Earlier bars are used for
rolling-factor warm-up, while each test window is evaluated independently and
starts with a newly initialized portfolio.

| Window | V6.2 net return | V6.5 net return | V6.5 net Sharpe | V6.5 turnover |
| --- | ---: | ---: | ---: | ---: |
| 2024 | 2.41% | 5.04% | 0.60 | 8.60x |
| 2025 | 22.63% | 25.88% | 1.95 | 8.75x |
| 2026 YTD | -5.63% | -0.45% | 0.00 | 9.49x |
| Stitched | 18.51% | 31.62% | N/A | N/A |

V6.5 improves all three windows and materially reduces the 2026 loss. It does
not fully solve regime stability because 2026 remains slightly negative and
the strategy still trails the long-only SPY benchmark over the broader study.

## Reproduction

Build the TDX-derived universe and V6 core universe:

```powershell
python scripts\build_tdx_us_universe.py --tdx-root F:\programs\new_tdx --output results\tdx_us_v5_full_universe\universe.csv --audit results\tdx_us_v5_full_universe\universe_audit.json
python scripts\build_tdx_us_v6_universe.py
```

Run the accepted V6.2 baseline, factor diagnostic, V6.5, and V6.5 annual
validation:

```powershell
python scripts\run_tdx_us_v62_core.py --tdx-root F:\programs\new_tdx
python scripts\diagnose_tdx_us_v62_factors_2026.py --tdx-root F:\programs\new_tdx
python scripts\run_tdx_us_v65_lowvol.py --tdx-root F:\programs\new_tdx
python scripts\run_tdx_us_v65_oos.py --tdx-root F:\programs\new_tdx
```

## Research Boundary

V6.5 is the current research candidate, not a production or live-ready
strategy. Remaining blockers include verified adjusted/total-return prices,
point-in-time universe membership and sector classification, historical
security-level borrow availability, wider untouched forward data, and paper
trading under executable order constraints.
