"""Run isolated V6.3 regime-gated V6.2 experiment."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import run_tdx_us_v5_backtest as base


SCENARIO = {
    "name": "v63_regime_gated_multifrequency",
    "week_52_high_weight": 1.0,
    "orthogonalize_week_52_high_to_momentum": True,
    "turnover_penalty": 4.0,
    "no_trade_band_bps": 5.0,
    "neutralization_strength": 0.75,
    "beta_neutralization_strength": 0.50,
    "sector_net_cap": 0.10,
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Run isolated TDX US V6.3 regime-gated backtest.")
    parser.add_argument("--tdx-root", type=Path, required=True)
    parser.add_argument("--universe", type=Path, default=Path("results/tdx_us_v6_core/universe.csv"))
    parser.add_argument("--output", type=Path, default=Path("results/tdx_us_v63_regime"))
    args = parser.parse_args()

    original_zscore = base._row_zscore
    original_evaluate = base._evaluate_portfolio
    call_number = 0

    def multifrequency_zscore(frame: pd.DataFrame) -> pd.DataFrame:
        nonlocal call_number
        call_number += 1
        scored = original_zscore(frame)
        if call_number in {2, 3, 6}:
            refresh = pd.Series(np.arange(len(scored.index)) % 5 == 0, index=scored.index)
            scored = scored.where(refresh, axis=0).ffill()
        return scored

    def regime_evaluate(weights, returns, prices, adv, sigma, config):
        market = returns.mean(axis=1)
        trend = market.rolling(20, min_periods=20).mean().shift(1)
        volatility = market.rolling(20, min_periods=20).std().shift(1)
        scale = pd.Series(1.0, index=returns.index)
        scale[(trend < 0.0) | (volatility > 0.02)] = 0.5
        scaled = weights.mul(scale, axis=0)
        return original_evaluate(scaled, returns, prices, adv, sigma, config)

    base.SCENARIO = SCENARIO
    base._row_zscore = multifrequency_zscore
    base._evaluate_portfolio = regime_evaluate
    try:
        base.run(args.tdx_root, args.universe, args.output, None, None)
    finally:
        base._row_zscore = original_zscore
        base._evaluate_portfolio = original_evaluate
    print(f"Saved isolated V6.3 result to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
