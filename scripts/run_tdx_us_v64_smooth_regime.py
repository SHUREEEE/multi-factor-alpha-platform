"""Run isolated V6.4 smoothed regime-gated experiment."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import run_tdx_us_v5_backtest as base


SCENARIO = {
    "name": "v64_smoothed_regime_gate",
    "week_52_high_weight": 1.0,
    "orthogonalize_week_52_high_to_momentum": True,
    "turnover_penalty": 4.0,
    "no_trade_band_bps": 5.0,
    "neutralization_strength": 0.75,
    "beta_neutralization_strength": 0.50,
    "sector_net_cap": 0.10,
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Run isolated TDX US V6.4 smooth regime backtest.")
    parser.add_argument("--tdx-root", type=Path, required=True)
    parser.add_argument("--universe", type=Path, default=Path("results/tdx_us_v6_core/universe.csv"))
    parser.add_argument("--output", type=Path, default=Path("results/tdx_us_v64_smooth_regime"))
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

    def smooth_regime_evaluate(weights, returns, prices, adv, sigma, config):
        market = returns.mean(axis=1)
        trend = market.rolling(20, min_periods=20).mean().shift(1)
        volatility = market.rolling(20, min_periods=20).std().shift(1)
        bad = ((trend < 0.0) | (volatility > 0.02)).astype(int)
        stress = bad.rolling(5, min_periods=3).sum().ge(3)
        recovery = (~bad.astype(bool)).rolling(5, min_periods=5).sum().ge(5)
        state = pd.Series(1.0, index=returns.index)
        active = False
        for date in state.index:
            if not active and bool(stress.loc[date]):
                active = True
            elif active and bool(recovery.loc[date]):
                active = False
            state.loc[date] = 0.75 if active else 1.0
        return original_evaluate(weights.mul(state, axis=0), returns, prices, adv, sigma, config)

    base.SCENARIO = SCENARIO
    base._row_zscore = multifrequency_zscore
    base._evaluate_portfolio = smooth_regime_evaluate
    try:
        base.run(args.tdx_root, args.universe, args.output, None, None)
    finally:
        base._row_zscore = original_zscore
        base._evaluate_portfolio = original_evaluate
    print(f"Saved isolated V6.4 result to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
