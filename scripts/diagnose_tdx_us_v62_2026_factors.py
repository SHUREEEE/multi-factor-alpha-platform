"""Diagnose 2026 V6.2 factor-sleeve performance on the TDX core universe."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from run_tdx_us_v5_backtest import _load_panels, _quantile_weights, _row_residual, _row_zscore
from src.backtest.pnl import compute_metrics, compute_pnl


def main() -> int:
    parser = argparse.ArgumentParser(description="Diagnose V6.2 factor sleeves in 2026.")
    parser.add_argument("--tdx-root", type=Path, required=True)
    parser.add_argument("--universe", type=Path, default=Path("results/tdx_us_v6_core/universe.csv"))
    parser.add_argument("--output", type=Path, default=Path("results/tdx_us_v62_factor_diagnosis_2026"))
    args = parser.parse_args()

    universe = pd.read_csv(args.universe).drop_duplicates("ticker").set_index("ticker")["sector"]
    close, volume, _mapping = _load_panels(args.tdx_root / "vipdoc" / "ds" / "lday", universe.index)
    returns = close.pct_change(fill_method=None).replace([np.inf, -np.inf], np.nan)
    invalid_jump = returns.abs() > 0.35
    returns = returns.mask(invalid_jump)
    factor_close = close.mask(invalid_jump).ffill(limit=1)
    eligible = close.notna().rolling(252, min_periods=252).sum().ge(240)
    liquid = volume.rolling(20, min_periods=10).mean().shift(1).gt(0)
    valid = eligible & liquid

    market = returns.mean(axis=1)
    market_var = market.rolling(60, min_periods=40).var()
    covariance = returns.rolling(60, min_periods=40).cov(market)
    stock_var = returns.rolling(60, min_periods=40).var()
    beta = covariance.div(market_var, axis=0).where(market_var > 0)
    idio_vol = -((stock_var - beta * covariance).clip(lower=0).pow(0.5))
    realized_vol = -returns.rolling(60, min_periods=40).std()
    reversal = -factor_close.pct_change(21, fill_method=None)
    high_52 = factor_close / factor_close.rolling(252, min_periods=126).max()
    momentum = factor_close.pct_change(252, fill_method=None).shift(21)

    signals = {
        "short_term_reversal": _row_zscore(reversal),
        "idiosyncratic_vol": _row_zscore(-idio_vol),
        "realized_vol": _row_zscore(-realized_vol),
        "week_52_high": _row_zscore(-high_52),
    }
    signals["week_52_high"] = _row_zscore(_row_residual(signals["week_52_high"], _row_zscore(momentum)))
    for name in ("idiosyncratic_vol", "realized_vol", "week_52_high"):
        refresh = pd.Series(np.arange(len(signals[name])) % 5 == 0, index=signals[name].index)
        signals[name] = signals[name].where(refresh, axis=0).ffill()
    denominator = sum(signal.notna().astype(float) for signal in signals.values()).replace(0, np.nan)
    signals["v62_composite"] = _row_zscore(sum(signals.values()) / denominator)

    test_returns = returns.where(valid)
    mask = (returns.index >= pd.Timestamp("2026-01-01")) & (returns.index <= pd.Timestamp("2026-12-31"))
    rows = []
    daily = []
    for name, signal in signals.items():
        weights = _quantile_weights(signal.where(valid), 10)
        pnl = compute_pnl(weights, test_returns).loc[mask].rename(name)
        metrics = compute_metrics(pnl)
        next_returns = test_returns.shift(-1)
        ic = signal.corrwith(next_returns, axis=1, method="spearman").loc[mask]
        rows.append(
            {
                "factor": name,
                "total_return": float((1.0 + pnl.fillna(0)).prod() - 1.0),
                "annual_return": float(metrics["annual_return"]),
                "sharpe": float(metrics["sharpe"]),
                "max_drawdown": float(metrics["max_drawdown"]),
                "mean_next_day_ic": float(ic.mean()),
                "ic_hit_rate": float((ic > 0).mean()),
                "days": int(len(pnl)),
            }
        )
        daily.append(pnl)
    args.output.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).sort_values("total_return", ascending=False).to_csv(args.output / "factor_summary.csv", index=False)
    pd.concat(daily, axis=1).to_parquet(args.output / "factor_daily_returns.parquet")
    print(f"Saved 2026 factor diagnosis to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
