"""Diagnose 2026 V6.2 factor-sleeve performance on the TDX core universe."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.run_tdx_us_v5_backtest import _load_panels, _quantile_weights, _row_residual, _row_zscore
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
    invalid = returns.abs() > 0.35
    returns = returns.mask(invalid)
    factor_close = close.mask(invalid).ffill(limit=1)
    market = returns.mean(axis=1)
    market_var = market.rolling(60, min_periods=40).var()
    covariance = returns.rolling(60, min_periods=40).cov(market)
    stock_var = returns.rolling(60, min_periods=40).var()
    beta = covariance.div(market_var, axis=0).where(market_var > 0)

    sleeves = {
        "short_term_reversal": _row_zscore(-factor_close.pct_change(21, fill_method=None)),
        "idiosyncratic_vol": _row_zscore((stock_var - beta * covariance).clip(lower=0).pow(0.5)),
        "realized_vol": _row_zscore(returns.rolling(60, min_periods=40).std()),
    }
    high = _row_zscore(-(factor_close / factor_close.rolling(252, min_periods=126).max()))
    momentum = _row_zscore(factor_close.pct_change(252, fill_method=None).shift(21))
    sleeves["orthogonalized_week52_high"] = _row_zscore(_row_residual(high, momentum))

    for name in ["idiosyncratic_vol", "realized_vol", "orthogonalized_week52_high"]:
        frame = sleeves[name]
        refresh = pd.Series(np.arange(len(frame.index)) % 5 == 0, index=frame.index)
        sleeves[name] = frame.where(refresh, axis=0).ffill()

    start = pd.Timestamp("2026-01-01")
    dates = returns.index[returns.index >= start]
    rows = []
    daily_frames = []
    for name, signal in sleeves.items():
        weights = _quantile_weights(signal, 10).reindex(index=returns.index, columns=returns.columns, fill_value=0.0)
        gross = compute_pnl(weights, returns).reindex(dates).fillna(0.0)
        turnover = weights.diff().abs().sum(axis=1).mul(0.5).reindex(dates).fillna(0.0)
        cost = turnover.shift(1).fillna(0.0) * 2.0 * 5.0 / 10_000.0
        net = gross - cost
        gross_metrics = compute_metrics(gross)
        net_metrics = compute_metrics(net)
        rows.append(
            {
                "factor": name,
                "gross_total_return": float((1.0 + gross).prod() - 1.0),
                "net_total_return": float((1.0 + net).prod() - 1.0),
                "gross_sharpe": float(gross_metrics["sharpe"]),
                "net_sharpe": float(net_metrics["sharpe"]),
                "max_drawdown": float(net_metrics["max_drawdown"]),
                "annual_turnover_x": float(turnover.mean() * 252.0),
            }
        )
        daily_frames.append(pd.DataFrame({"date": dates, "factor": name, "gross_pnl": gross.values, "net_pnl": net.values}))

    args.output.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).sort_values("net_total_return", ascending=False).to_csv(args.output / "factor_summary.csv", index=False)
    pd.concat(daily_frames, ignore_index=True).to_parquet(args.output / "factor_daily.parquet", index=False)
    print(f"Saved 2026 factor diagnosis to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
