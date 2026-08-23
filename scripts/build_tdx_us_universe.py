"""Build an auditable US-stock universe from TDX block and daily-bar files."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import struct
import sys

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.manifest_utils import portable_manifest_path


RECORD = struct.Struct("<IfffffII")
SYMBOL_PATTERN = re.compile(r"^[A-Z]{1,6}(?:\.[A-Z])?$")
CORE_SECTORS = {
    "美股-科技类": "Technology",
    "美股-金融类": "Financials",
    "美股-制造业": "Industrials",
    "美股-大消费": "Consumer",
    "美股-媒体类": "Communication Services",
    "美股-生物医药": "Health Care",
    "美股-生命科学": "Health Care",
    "美股-新能源车": "Consumer Discretionary",
    "美股-钢铁概念": "Materials",
    "美股-煤炭概念": "Energy",
    "美股-天然气": "Energy",
    "美股-REITs": "Real Estate",
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a liquid TDX US common-stock universe.")
    parser.add_argument("--tdx-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--min-bars", type=int, default=252)
    parser.add_argument("--min-price", type=float, default=1.0)
    parser.add_argument("--min-dollar-volume", type=float, default=1_000_000.0)
    args = parser.parse_args()
    frame, audit = build_universe(args.tdx_root, args.min_bars, args.min_price, args.min_dollar_volume)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(args.output, index=False)
    args.audit.write_text(json.dumps(audit, indent=2), encoding="utf-8")
    print(f"Saved {len(frame)} TDX US stocks to {args.output}")
    return 0


def build_universe(tdx_root: Path, min_bars: int, min_price: float, min_dollar_volume: float) -> tuple[pd.DataFrame, dict[str, object]]:
    blocks = _read_blocks(tdx_root / "T0002" / "hq_cache" / "mgblock.dat")
    etfs = {symbol for name, symbols in blocks.items() if "ETF" in name.upper() for symbol in symbols}
    candidates = {symbol for name, symbols in blocks.items() if "ETF" not in name.upper() for symbol in symbols}
    candidates -= etfs
    candidates = {symbol for symbol in candidates if SYMBOL_PATTERN.fullmatch(symbol)}

    old_sector_path = Path(__file__).resolve().parents[1] / "results" / "pillar5_artifacts" / "v3_sector_map.csv"
    old_sectors = pd.read_csv(old_sector_path).drop_duplicates("ticker").set_index("ticker")["sector"].to_dict()
    sector_hints: dict[str, str] = {}
    for block_name, sector in CORE_SECTORS.items():
        for symbol in blocks.get(block_name, []):
            sector_hints.setdefault(symbol, sector)

    daily_root = tdx_root / "vipdoc" / "ds" / "lday"
    rows = []
    rejected = {"missing_file": 0, "short_history": 0, "stale": 0, "low_price": 0, "illiquid": 0}
    latest_dates = []
    raw: dict[str, tuple[int, float, float]] = {}
    for symbol in candidates:
        path = daily_root / f"74#{symbol}.day"
        if not path.exists():
            rejected["missing_file"] += 1
            continue
        records = list(RECORD.iter_unpack(path.read_bytes()))
        if not records:
            rejected["short_history"] += 1
            continue
        latest_dates.append(records[-1][0])
        closes = np.array([record[4] for record in records[-20:]], dtype=float)
        amounts = np.array([record[5] for record in records[-20:]], dtype=float)
        raw[symbol] = (len(records), float(closes[-1]), float(np.nanmedian(amounts)))
    latest_date = max(latest_dates)
    for symbol, (bars, price, dollar_volume) in raw.items():
        path = daily_root / f"74#{symbol}.day"
        last_date = next(RECORD.iter_unpack(path.read_bytes()[-RECORD.size:]))[0]
        if bars < min_bars:
            rejected["short_history"] += 1
        elif last_date < latest_date:
            rejected["stale"] += 1
        elif price < min_price:
            rejected["low_price"] += 1
        elif dollar_volume < min_dollar_volume:
            rejected["illiquid"] += 1
        else:
            rows.append(
                {
                    "ticker": symbol.replace(".", "-"),
                    "sector": old_sectors.get(symbol.replace(".", "-"), sector_hints.get(symbol, "Unknown")),
                    "tdx_symbol": symbol,
                    "bars": bars,
                    "last_price": price,
                    "median_dollar_volume_20d": dollar_volume,
                }
            )
    frame = pd.DataFrame(rows).sort_values("ticker").reset_index(drop=True)
    audit = {
        "source": portable_manifest_path(tdx_root, PROJECT_ROOT, "TDX_ROOT"),
        "latest_date": str(latest_date),
        "non_etf_block_candidates": len(candidates),
        "explicit_etf_symbols_excluded": len(etfs),
        "accepted": len(frame),
        "known_sector": int(frame["sector"].ne("Unknown").sum()),
        "filters": {"min_bars": min_bars, "min_price": min_price, "min_median_dollar_volume_20d": min_dollar_volume},
        "rejected": rejected,
    }
    return frame, audit


def _read_blocks(path: Path) -> dict[str, list[str]]:
    blocks: dict[str, list[str]] = {}
    active = ""
    for raw_line in path.read_text(encoding="gbk", errors="ignore").splitlines():
        line = raw_line.strip()
        if line.startswith("#"):
            active = line[1:]
            blocks.setdefault(active, [])
        elif active and line:
            blocks[active].append(line)
    return blocks


if __name__ == "__main__":
    raise SystemExit(main())
