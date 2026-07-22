"""Run isolated walk-forward-style OOS windows for V6.2."""

from __future__ import annotations

import argparse
import json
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


def _multifrequency_wrapper():
    original = base._row_zscore
    call_number = 0

    def wrapped(frame: pd.DataFrame) -> pd.DataFrame:
        nonlocal call_number
        call_number += 1
        scored = original(frame)
        if call_number in {2, 3, 6}:
            refresh = pd.Series(np.arange(len(scored.index)) % 5 == 0, index=scored.index)
            scored = scored.where(refresh, axis=0).ffill()
        return scored

    return original, wrapped


def main() -> int:
    parser = argparse.ArgumentParser(description="Run V6.2 OOS windows.")
    parser.add_argument("--tdx-root", type=Path, required=True)
    parser.add_argument("--universe", type=Path, default=Path("results/tdx_us_v6_core/universe.csv"))
    parser.add_argument("--output", type=Path, default=Path("results/tdx_us_v62_oos"))
    args = parser.parse_args()
    windows = {
        "2024": ("2024-01-01", "2024-12-31"),
        "2025": ("2025-01-01", "2025-12-31"),
        "2026_ytd": ("2026-01-01", "2026-12-31"),
    }
    args.output.mkdir(parents=True, exist_ok=True)
    rows = []
    base.SCENARIO = SCENARIO
    for name, (start, end) in windows.items():
        original, wrapped = _multifrequency_wrapper()
        base._row_zscore = wrapped
        window_dir = args.output / name
        try:
            base.run(args.tdx_root, args.universe, window_dir, start, end)
        finally:
            base._row_zscore = original
        metrics = json.loads((window_dir / "metrics.json").read_text(encoding="utf-8"))
        rows.append({"window": name, **metrics})
    summary = pd.DataFrame(rows)
    summary.to_csv(args.output / "oos_summary.csv", index=False)
    (args.output / "README.md").write_text(
        "# V6.2 Out-of-Sample Validation\n\n"
        "Each window uses the fixed V6.2 parameters and the V6 core universe.\n"
        "Historical bars before the window are used only for rolling-factor warm-up;\n"
        "no parameter is selected from the test-window result.\n",
        encoding="utf-8",
    )
    print(f"Saved V6.2 OOS summary to {args.output / 'oos_summary.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
