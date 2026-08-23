"""Replay the selected V5 strategy on US daily bars stored by TDX."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone

UTC = timezone.utc
import json
from pathlib import Path
import struct
import sys

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.run_tdx_v5_backtest import CONFIG, SCENARIO, _quantile_weights, _row_residual, _row_zscore
from scripts.manifest_utils import portable_manifest_path
from scripts.run_v5_portfolio_experiments import _evaluate_portfolio, _optimize_panel


US_DAY_RECORD = struct.Struct("<IfffffII")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run selected V5 strategy on TDX US daily bars.")
    parser.add_argument("--tdx-root", type=Path, required=True)
    parser.add_argument("--universe", type=Path, default=PROJECT_ROOT / "results" / "pillar5_artifacts" / "v3_sector_map.csv")
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT / "results" / "tdx_us_v5_latest")
    parser.add_argument("--start-date")
    parser.add_argument("--end-date")
    args = parser.parse_args()
    run(args.tdx_root, args.universe, args.output, args.start_date, args.end_date)
    print(f"Saved TDX US V5 replay to {args.output}")
    return 0


def run(tdx_root: Path, universe_path: Path, output: Path, start_date: str | None, end_date: str | None) -> None:
    universe = pd.read_csv(universe_path).drop_duplicates("ticker").set_index("ticker")["sector"]
    close, volume, mapping = _load_panels(tdx_root / "vipdoc" / "ds" / "lday", universe.index)
    source_start, source_end = close.index.min(), close.index.max()
    returns = close.pct_change(fill_method=None).replace([np.inf, -np.inf], np.nan)

    # The local TDX US feed exposes raw closes. Mask split-sized jumps so they are
    # not interpreted as either factor alpha or portfolio PnL.
    invalid_jump = returns.abs() > 0.35
    returns = returns.mask(invalid_jump)
    factor_close = close.mask(invalid_jump).ffill(limit=1)
    eligible = close.notna().rolling(252, min_periods=252).sum().ge(240)
    liquid = volume.rolling(20, min_periods=10).mean().shift(1).gt(0)
    valid = eligible & liquid
    returns = returns.where(valid)

    market = returns.mean(axis=1)
    market_var = market.rolling(60, min_periods=40).var()
    covariance = returns.rolling(60, min_periods=40).cov(market)
    stock_var = returns.rolling(60, min_periods=40).var()
    beta = covariance.div(market_var, axis=0).where(market_var > 0)
    idio_vol = -((stock_var - beta * covariance).clip(lower=0).pow(0.5))
    realized_vol = -returns.rolling(60, min_periods=40).std()
    reversal = -factor_close.pct_change(21, fill_method=None)
    high_52 = factor_close / factor_close.rolling(252, min_periods=126).max()
    momentum = factor_close.pct_change(252, fill_method=None).shift(21)

    adjusted = {
        "short_term_reversal": _row_zscore(reversal),
        "idiosyncratic_vol": _row_zscore(-idio_vol),
        "realized_vol": _row_zscore(-realized_vol),
        "week_52_high": _row_zscore(-high_52),
    }
    adjusted["week_52_high"] = _row_zscore(_row_residual(adjusted["week_52_high"], _row_zscore(momentum)))
    denominator = sum(frame.notna().astype(float) for frame in adjusted.values()).replace(0, np.nan)
    composite = _row_zscore(sum(adjusted.values()) / denominator).where(valid)

    start = pd.Timestamp(start_date) if start_date else composite.dropna(how="all").index.min()
    end = pd.Timestamp(end_date) if end_date else source_end
    dates = close.index[(close.index >= start) & (close.index <= end)]
    close, volume, returns, composite, beta = [frame.reindex(dates) for frame in (close, volume, returns, composite, beta)]
    raw_weights = _quantile_weights(composite, CONFIG["n_quantiles"])
    sectors = universe.reindex(close.columns).fillna("Unknown")
    adv = (close * volume).rolling(CONFIG["adv_window"], min_periods=5).mean().shift(1)
    sigma = returns.rolling(20, min_periods=5).std().shift(1)
    weights, diagnostics = _optimize_panel(raw_weights, sectors, beta, adv, CONFIG, SCENARIO)
    daily, summary = _evaluate_portfolio(weights, returns, close, adv, sigma, CONFIG)

    spy = _load_us_day_file(tdx_root / "vipdoc" / "ds" / "lday" / "74#SPY.day")["close"]
    benchmark = spy.pct_change(fill_method=None).reindex(dates).rename("spy_return")
    daily = daily.join(benchmark)
    daily["net_nav"] = (1.0 + daily["net_pnl"].fillna(0)).cumprod()
    daily["gross_nav"] = (1.0 + daily["gross_pnl"].fillna(0)).cumprod()
    daily["spy_nav"] = (1.0 + daily["spy_return"].fillna(0)).cumprod()

    output.mkdir(parents=True, exist_ok=True)
    daily.to_parquet(output / "daily_results.parquet")
    weights.columns.name = "ticker"
    weights.stack().rename("weight").reset_index().to_parquet(output / "weights.parquet", index=False)
    summary.update(
        {
            "source_start": source_start.strftime("%Y-%m-%d"),
            "source_end": source_end.strftime("%Y-%m-%d"),
            "backtest_start": dates.min().strftime("%Y-%m-%d"),
            "backtest_end": dates.max().strftime("%Y-%m-%d"),
            "n_universe_stocks": int(len(universe)),
            "n_loaded_stocks": int(len(close.columns)),
            "average_daily_eligible_stocks": float(composite.notna().sum(axis=1).mean()),
            "spy_total_return": float(daily["spy_nav"].iloc[-1] - 1.0),
            "net_total_return": float(daily["net_nav"].iloc[-1] - 1.0),
            "gross_total_return": float(daily["gross_nav"].iloc[-1] - 1.0),
            "average_abs_beta_exposure": float(diagnostics["beta_exposure"].abs().mean()),
            "average_max_sector_net": float(diagnostics["max_sector_net"].mean()),
        }
    )
    (output / "metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    manifest = {
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "tdx_root": portable_manifest_path(tdx_root, PROJECT_ROOT, "TDX_ROOT"),
        "universe_file": portable_manifest_path(universe_path, PROJECT_ROOT, "UNIVERSE_FILE"),
        "scenario": SCENARIO,
        "cost_config": CONFIG,
        "tdx_symbol_mapping": mapping,
        "price_adjustment": "raw_close_with_abs_returns_over_35pct_masked",
        "warnings": [
            "The local TDX US daily feed contains raw closes; split-sized returns are masked, but dividends and smaller corporate actions remain unadjusted.",
            "The fixed project universe is current-constituent based and therefore retains survivorship bias.",
            "Borrow cost is a 50 bps annual proxy; historical security-level borrow availability is unavailable.",
        ],
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def _load_panels(root: Path, tickers: pd.Index) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, str]]:
    closes: dict[str, pd.Series] = {}
    volumes: dict[str, pd.Series] = {}
    mapping: dict[str, str] = {}
    for ticker in tickers.astype(str):
        tdx_symbol = ticker.replace("-", ".")
        path = root / f"74#{tdx_symbol}.day"
        if not path.exists():
            continue
        frame = _load_us_day_file(path)
        if len(frame) < 252:
            continue
        closes[ticker] = frame["close"]
        volumes[ticker] = frame["volume"]
        if ticker != tdx_symbol:
            mapping[ticker] = tdx_symbol
    return pd.DataFrame(closes).sort_index(), pd.DataFrame(volumes).sort_index(), mapping


def _load_us_day_file(path: Path) -> pd.DataFrame:
    rows = []
    data = path.read_bytes()
    for date, _open, _high, _low, close, _amount, volume, _reserved in US_DAY_RECORD.iter_unpack(
        data[: len(data) // US_DAY_RECORD.size * US_DAY_RECORD.size]
    ):
        if np.isfinite(close) and close > 0 and volume >= 0:
            rows.append((pd.to_datetime(str(date), format="%Y%m%d"), float(close), float(volume)))
    return pd.DataFrame(rows, columns=["date", "close", "volume"]).drop_duplicates("date", keep="last").set_index("date")


if __name__ == "__main__":
    raise SystemExit(main())
