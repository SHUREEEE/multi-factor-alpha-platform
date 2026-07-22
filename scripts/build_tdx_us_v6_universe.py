"""Build the isolated V6 core universe from the TDX-derived V5 universe."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd


def main() -> int:
    parser = argparse.ArgumentParser(description="Build V6 quality/liquidity screened universe.")
    parser.add_argument("--input", type=Path, default=Path("results/tdx_us_v5_full_universe/universe.csv"))
    parser.add_argument("--output", type=Path, default=Path("results/tdx_us_v6_core/universe.csv"))
    parser.add_argument("--audit", type=Path, default=Path("results/tdx_us_v6_core/universe_audit.json"))
    parser.add_argument("--min-bars", type=int, default=500)
    parser.add_argument("--min-dollar-volume", type=float, default=10_000_000.0)
    args = parser.parse_args()

    source = pd.read_csv(args.input)
    selected = source[(source["bars"] >= args.min_bars) & (source["median_dollar_volume_20d"] >= args.min_dollar_volume)].copy()
    selected = selected.sort_values("ticker").reset_index(drop=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    selected.to_csv(args.output, index=False)
    audit = {
        "version": "v6_core_quality_liquidity",
        "input": str(args.input),
        "input_stocks": int(len(source)),
        "selected_stocks": int(len(selected)),
        "min_bars": args.min_bars,
        "min_median_dollar_volume_20d": args.min_dollar_volume,
        "unknown_sector_count": int(selected["sector"].eq("Unknown").sum()),
    }
    args.audit.write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(f"Saved {len(selected)} V6 core stocks to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
