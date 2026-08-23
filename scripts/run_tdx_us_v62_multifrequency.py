"""Run isolated V6.2 factor-half-life-aware multi-frequency experiment."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import run_tdx_us_v5_backtest as base


V62_SCENARIO = {
    "name": "v62_factor_half_life_multifrequency",
    "week_52_high_weight": 1.0,
    "orthogonalize_week_52_high_to_momentum": True,
    "turnover_penalty": 4.0,
    "no_trade_band_bps": 5.0,
    "neutralization_strength": 0.75,
    "beta_neutralization_strength": 0.50,
    "sector_net_cap": 0.10,
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Run isolated TDX US V6.2 multi-frequency backtest.")
    parser.add_argument("--tdx-root", type=Path, required=True)
    parser.add_argument("--universe", type=Path, default=Path("results/tdx_us_v6_core/universe.csv"))
    parser.add_argument("--output", type=Path, default=Path("results/tdx_us_v62_multifrequency"))
    args = parser.parse_args()

    original_zscore = base._row_zscore
    call_number = 0

    def half_life_zscore(frame: pd.DataFrame) -> pd.DataFrame:
        nonlocal call_number
        call_number += 1
        scored = original_zscore(frame)
        # Calls in base.run: reversal, idio vol, realized vol, 52-week high,
        # momentum, orthogonalized 52-week high, final composite. Slow factors
        # are held between five-trading-day refreshes; reversal stays daily.
        if call_number in {2, 3, 6}:
            refresh = np.arange(len(scored.index)) % 5 == 0
            scored = scored.where(refresh[:, None]).ffill()
        return scored

    base.SCENARIO = V62_SCENARIO
    base._row_zscore = half_life_zscore
    try:
        base.run(args.tdx_root, args.universe, args.output, None, None)
    finally:
        base._row_zscore = original_zscore
    print(f"Saved isolated V6.2 result to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
