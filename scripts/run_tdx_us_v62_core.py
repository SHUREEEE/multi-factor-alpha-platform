"""Run isolated V6.2 factor-half-life-aware multi-frequency experiment."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import run_tdx_us_v5_backtest as base


SCENARIO = {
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
        # base.run calls z-score for reversal, idio vol, realized vol,
        # 52-week high, momentum, orthogonalized high, then the composite.
        if call_number in {2, 3, 6}:
            refresh = pd.Series(np.arange(len(scored.index)) % 5 == 0, index=scored.index)
            scored = scored.where(refresh, axis=0).ffill()
        return scored

    base.SCENARIO = SCENARIO
    base._row_zscore = half_life_zscore
    try:
        base.run(args.tdx_root, args.universe, args.output, None, None)
    finally:
        base._row_zscore = original_zscore
    print(f"Saved isolated V6.2 result to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
