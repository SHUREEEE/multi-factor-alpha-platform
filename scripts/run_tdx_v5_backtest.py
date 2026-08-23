"""Replay the selected V5 price-factor strategy on a local TDX daily database."""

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

from scripts.run_v5_portfolio_experiments import _evaluate_portfolio, _optimize_panel
from scripts.manifest_utils import portable_manifest_path


DAY_RECORD = struct.Struct("<IIIIIfII")
SCENARIO = {
    "name": "orthogonalized_week52_cost_aware",
    "week_52_high_weight": 1.0,
    "orthogonalize_week_52_high_to_momentum": True,
    "turnover_penalty": 4.0,
    "no_trade_band_bps": 5.0,
    "neutralization_strength": 0.75,
    "beta_neutralization_strength": 0.50,
    "sector_net_cap": 0.10,
}
CONFIG = {
    "linear_cost_bps": 5.0,
    "impact_coefficient": 0.10,
    "borrow_cost_bps_annual": 50.0,
    "portfolio_size_usd": 25_000_000.0,
    "beta_window": 60,
    "adv_window": 20,
    "n_quantiles": 10,
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Run selected V5 strategy on TDX .day files.")
    parser.add_argument("--tdx-root", type=Path, required=True, help="TDX installation root containing vipdoc and T0002.")
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT / "results" / "tdx_v5_latest")
    parser.add_argument("--start-date")
    parser.add_argument("--end-date")
    args = parser.parse_args()
    run(args.tdx_root, args.output, args.start_date, args.end_date)
    print(f"Saved TDX V5 replay to {args.output}")
    return 0


def run(tdx_root: Path, output: Path, start_date: str | None, end_date: str | None) -> None:
    close, volume = _load_stock_panels(tdx_root / "vipdoc")
    source_start, source_end = close.index.min(), close.index.max()
    returns = close.pct_change(fill_method=None).replace([np.inf, -np.inf], np.nan)

    # Raw TDX closes are not corporate-action adjusted. Remove mechanically impossible
    # jumps from factor and PnL inputs rather than treating ex-right gaps as alpha.
    invalid_jump = returns.abs() > 0.25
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
    composite = sum(adjusted.values()) / sum(frame.notna().astype(float) for frame in adjusted.values()).replace(0, np.nan)
    composite = _row_zscore(composite).where(valid)

    if start_date:
        start = pd.Timestamp(start_date)
    else:
        start = composite.dropna(how="all").index.min()
    end = pd.Timestamp(end_date) if end_date else source_end
    dates = close.index[(close.index >= start) & (close.index <= end)]
    close, volume, returns, composite, beta = [frame.reindex(dates) for frame in (close, volume, returns, composite, beta)]

    raw_weights = _quantile_weights(composite, CONFIG["n_quantiles"])
    sectors = _load_sectors(tdx_root / "T0002" / "hq_cache" / "tdxhy.cfg", close.columns)
    adv = (close * volume).rolling(CONFIG["adv_window"], min_periods=5).mean().shift(1)
    sigma = returns.rolling(20, min_periods=5).std().shift(1)
    weights, diagnostics = _optimize_panel(raw_weights, sectors, beta, adv, CONFIG, SCENARIO)
    daily, summary = _evaluate_portfolio(weights, returns, close, adv, sigma, CONFIG)

    benchmark = _load_day_file(tdx_root / "vipdoc" / "sh" / "lday" / "sh000300.day")["close"]
    benchmark = benchmark.pct_change(fill_method=None).reindex(dates).rename("csi300_return")
    daily = daily.join(benchmark)
    daily["net_nav"] = (1.0 + daily["net_pnl"].fillna(0)).cumprod()
    daily["gross_nav"] = (1.0 + daily["gross_pnl"].fillna(0)).cumprod()
    daily["csi300_nav"] = (1.0 + daily["csi300_return"].fillna(0)).cumprod()

    output.mkdir(parents=True, exist_ok=True)
    daily.to_parquet(output / "daily_results.parquet")
    weights.stack().rename("weight").reset_index().to_parquet(output / "weights.parquet", index=False)
    pd.DataFrame({"sector": sectors}).to_csv(output / "universe_sectors.csv")
    summary.update(
        {
            "source_start": source_start.strftime("%Y-%m-%d"),
            "source_end": source_end.strftime("%Y-%m-%d"),
            "backtest_start": dates.min().strftime("%Y-%m-%d"),
            "backtest_end": dates.max().strftime("%Y-%m-%d"),
            "n_stocks": int(close.notna().any().sum()),
            "average_daily_eligible_stocks": float(composite.notna().sum(axis=1).mean()),
            "csi300_total_return": float(daily["csi300_nav"].iloc[-1] - 1.0),
            "net_total_return": float(daily["net_nav"].iloc[-1] - 1.0),
            "gross_total_return": float(daily["gross_nav"].iloc[-1] - 1.0),
            "average_abs_beta_exposure": float(diagnostics["beta_exposure"].abs().mean()),
            "average_max_sector_net": float(diagnostics["max_sector_net"].mean()),
        }
    )
    (output / "metrics.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    manifest = {
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "tdx_root": portable_manifest_path(tdx_root, PROJECT_ROOT, "TDX_ROOT"),
        "scenario": SCENARIO,
        "cost_config": CONFIG,
        "universe": "Shanghai, Shenzhen and Beijing ordinary shares by code prefix",
        "price_adjustment": "raw_close_with_abs_returns_over_25pct_masked",
        "shorting_assumption": "theoretical_individual_stock_short_book",
        "warnings": [
            "TDX .day close is not dividend/split adjusted; jumps above 25% are masked but smaller ex-right moves remain.",
            "A-share individual-stock shorting and borrow availability are not modeled; the short book is theoretical.",
            "Survivorship and point-in-time ST/listing-status filters are unavailable in this local daily-price database.",
        ],
    }
    (output / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


def _load_stock_panels(vipdoc: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    series_close: dict[str, pd.Series] = {}
    series_volume: dict[str, pd.Series] = {}
    prefixes = {"sh": ("600", "601", "603", "605", "688", "689"), "sz": ("000", "001", "002", "003", "300", "301"), "bj": ("4", "8", "9")}
    for market, allowed in prefixes.items():
        for path in (vipdoc / market / "lday").glob(f"{market}*.day"):
            code = path.stem[2:]
            if not code.startswith(allowed):
                continue
            frame = _load_day_file(path)
            if len(frame) < 126:
                continue
            ticker = f"{market.upper()}{code}"
            series_close[ticker] = frame["close"]
            series_volume[ticker] = frame["volume"]
    return pd.DataFrame(series_close).sort_index(), pd.DataFrame(series_volume).sort_index()


def _load_day_file(path: Path) -> pd.DataFrame:
    data = path.read_bytes()
    rows = []
    for record in DAY_RECORD.iter_unpack(data[: len(data) // DAY_RECORD.size * DAY_RECORD.size]):
        date, _open, _high, _low, close, _amount, volume, _reserved = record
        if close > 0 and volume >= 0:
            rows.append((pd.to_datetime(str(date), format="%Y%m%d"), close / 100.0, float(volume)))
    if not rows:
        return pd.DataFrame(columns=["close", "volume"], index=pd.DatetimeIndex([], name="date"))
    return pd.DataFrame(rows, columns=["date", "close", "volume"]).drop_duplicates("date", keep="last").set_index("date")


def _load_sectors(path: Path, tickers: pd.Index) -> pd.Series:
    mapping: dict[str, str] = {}
    market_prefix = {"0": "SZ", "1": "SH", "2": "BJ"}
    with path.open("r", encoding="gbk", errors="ignore") as handle:
        for line in handle:
            fields = line.rstrip().split("|")
            if len(fields) >= 3 and fields[0] in market_prefix and fields[2]:
                mapping[f"{market_prefix[fields[0]]}{fields[1]}"] = fields[2]
    return pd.Series(tickers.map(mapping).fillna("UNKNOWN"), index=tickers, name="sector")


def _row_zscore(frame: pd.DataFrame) -> pd.DataFrame:
    mean = frame.mean(axis=1)
    std = frame.std(axis=1).replace(0, np.nan)
    return frame.sub(mean, axis=0).div(std, axis=0)


def _row_residual(y: pd.DataFrame, x: pd.DataFrame) -> pd.DataFrame:
    x_centered = x.sub(x.mean(axis=1), axis=0)
    y_centered = y.sub(y.mean(axis=1), axis=0)
    slope = (x_centered * y_centered).sum(axis=1).div((x_centered * x_centered).sum(axis=1).replace(0, np.nan))
    return y_centered - x_centered.mul(slope, axis=0)


def _quantile_weights(composite: pd.DataFrame, n_quantiles: int) -> pd.DataFrame:
    ranks = composite.rank(axis=1, pct=True, method="first")
    longs = ranks > 1.0 - 1.0 / n_quantiles
    shorts = ranks <= 1.0 / n_quantiles
    return longs.div(longs.sum(axis=1).replace(0, np.nan), axis=0).fillna(0) - shorts.div(shorts.sum(axis=1).replace(0, np.nan), axis=0).fillna(0)


if __name__ == "__main__":
    raise SystemExit(main())
