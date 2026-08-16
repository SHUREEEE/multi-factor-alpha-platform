"""Run the isolated V6.1 turnover-control experiment on the V6 core universe."""

from __future__ import annotations

import argparse
from pathlib import Path

import scripts.run_tdx_us_v5_backtest as base


V61_SCENARIO = {
    "name": "v61_core_turnover_control",
    "week_52_high_weight": 1.0,
    "orthogonalize_week_52_high_to_momentum": True,
    "turnover_penalty": 12.0,
    "no_trade_band_bps": 10.0,
    "neutralization_strength": 0.75,
    "beta_neutralization_strength": 0.50,
    "sector_net_cap": 0.10,
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Run isolated TDX US V6.1 turnover-control backtest.")
    parser.add_argument("--tdx-root", type=Path, required=True)
    parser.add_argument("--universe", type=Path, default=Path("results/tdx_us_v6_core/universe.csv"))
    parser.add_argument("--output", type=Path, default=Path("results/tdx_us_v61_turnover_control"))
    parser.add_argument("--start-date")
    parser.add_argument("--end-date")
    args = parser.parse_args()

    base.SCENARIO = V61_SCENARIO
    base.run(args.tdx_root, args.universe, args.output, args.start_date, args.end_date)
    print(f"Saved isolated V6.1 result to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
