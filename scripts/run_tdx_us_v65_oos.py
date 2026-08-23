"""Run isolated annual OOS windows for V6.5 low-volatility strategy."""

from __future__ import annotations

import argparse
import json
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


def _wrapper():
    original = base._row_zscore
    call_number = 0

    def wrapped(frame: pd.DataFrame) -> pd.DataFrame:
        nonlocal call_number
        call_number += 1
        scored = original(frame)
        if call_number in {1, 6}:
            return scored * 0.0
        if call_number in {2, 3}:
            refresh = pd.Series(np.arange(len(scored.index)) % 5 == 0, index=scored.index)
            return scored.where(refresh, axis=0).ffill()
        return scored

    return original, wrapped


def main() -> int:
    parser = argparse.ArgumentParser(description="Run V6.5 annual OOS windows.")
    parser.add_argument("--tdx-root", type=Path, required=True)
    parser.add_argument("--universe", type=Path, default=Path("results/tdx_us_v6_core/universe.csv"))
    parser.add_argument("--output", type=Path, default=Path("results/tdx_us_v65_oos"))
    args = parser.parse_args()
    windows = {"2024": ("2024-01-01", "2024-12-31"), "2025": ("2025-01-01", "2025-12-31"), "2026_ytd": ("2026-01-01", "2026-12-31")}
    args.output.mkdir(parents=True, exist_ok=True)
    rows = []
    base.SCENARIO = SCENARIO
    for name, (start, end) in windows.items():
        original, wrapped = _wrapper()
        base._row_zscore = wrapped
        try:
            base.run(args.tdx_root, args.universe, args.output / name, start, end)
        finally:
            base._row_zscore = original
        metrics = json.loads((args.output / name / "metrics.json").read_text(encoding="utf-8"))
        rows.append({"window": name, **metrics})
    pd.DataFrame(rows).to_csv(args.output / "oos_summary.csv", index=False)
    print(f"Saved V6.5 OOS results to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
