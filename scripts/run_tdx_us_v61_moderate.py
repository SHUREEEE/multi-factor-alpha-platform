"""Run the viable, moderate V6.1 turnover-control candidate."""

from __future__ import annotations

import argparse
from pathlib import Path

import run_tdx_us_v5_backtest as base


SCENARIO = {
    "name": "v61_core_moderate_turnover_control",
    "week_52_high_weight": 1.0,
    "orthogonalize_week_52_high_to_momentum": True,
    "turnover_penalty": 6.0,
    "no_trade_band_bps": 7.5,
    "neutralization_strength": 0.75,
    "beta_neutralization_strength": 0.50,
    "sector_net_cap": 0.10,
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Run moderate isolated TDX US V6.1 candidate.")
    parser.add_argument("--tdx-root", type=Path, required=True)
    parser.add_argument("--universe", type=Path, default=Path("results/tdx_us_v6_core/universe.csv"))
    parser.add_argument("--output", type=Path, default=Path("results/tdx_us_v61_moderate"))
    args = parser.parse_args()
    base.SCENARIO = SCENARIO
    base.run(args.tdx_root, args.universe, args.output, None, None)
    print(f"Saved moderate V6.1 candidate to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
