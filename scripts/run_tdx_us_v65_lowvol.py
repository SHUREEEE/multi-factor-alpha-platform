"""Run isolated V6.5 low-volatility-only factor experiment."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import run_tdx_us_v5_backtest as base


SCENARIO = {
    "name": "v65_lowvol_only",
    "week_52_high_weight": 0.0,
    "orthogonalize_week_52_high_to_momentum": False,
    "turnover_penalty": 4.0,
    "no_trade_band_bps": 5.0,
    "neutralization_strength": 0.75,
    "beta_neutralization_strength": 0.50,
    "sector_net_cap": 0.10,
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Run isolated TDX US V6.5 low-volatility backtest.")
    parser.add_argument("--tdx-root", type=Path, required=True)
    parser.add_argument("--universe", type=Path, default=Path("results/tdx_us_v6_core/universe.csv"))
    parser.add_argument("--output", type=Path, default=Path("results/tdx_us_v65_lowvol"))
    parser.add_argument("--start-date")
    parser.add_argument("--end-date")
    args = parser.parse_args()

    original_zscore = base._row_zscore
    call_number = 0

    def lowvol_only_zscore(frame: pd.DataFrame) -> pd.DataFrame:
        nonlocal call_number
        call_number += 1
        scored = original_zscore(frame)
        # base.run call order: reversal, idio vol, realized vol, 52-week high,
        # momentum, orthogonalized high, final composite. Remove reversal and
        # the final high sleeve; refresh both low-vol sleeves every five days.
        if call_number in {1, 6}:
            return scored * 0.0
        if call_number in {2, 3}:
            refresh = pd.Series(np.arange(len(scored.index)) % 5 == 0, index=scored.index)
            return scored.where(refresh, axis=0).ffill()
        return scored

    base.SCENARIO = SCENARIO
    base._row_zscore = lowvol_only_zscore
    try:
        base.run(args.tdx_root, args.universe, args.output, args.start_date, args.end_date)
    finally:
        base._row_zscore = original_zscore
    print(f"Saved isolated V6.5 result to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
