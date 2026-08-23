"""Tests for the V5 experiment driver."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from scripts.run_v5_portfolio_experiments import build_factor_variant, run_v5_experiments


def _factor_panel(dates: pd.DatetimeIndex, tickers: list[str]) -> pd.DataFrame:
    index = pd.MultiIndex.from_product([dates, tickers], names=["date", "ticker"])
    base = np.tile(np.linspace(-1.0, 1.0, len(tickers)), len(dates))
    time = np.repeat(np.sin(np.arange(len(dates)) / 5.0), len(tickers))
    return pd.DataFrame(
        {
            "momentum_12_1": base + 0.1 * time,
            "short_term_reversal": -base + 0.2 * time,
            "week_52_high": 0.8 * base + 0.2 * np.roll(base, 1),
            "idiosyncratic_vol": np.abs(base) + 0.1 * time,
            "realized_vol": np.abs(base) + 0.2 * time,
        },
        index=index,
    )


def test_drop_week52_variant_is_invariant_to_week52_values() -> None:
    dates = pd.bdate_range("2024-01-02", periods=5)
    tickers = [f"T{i:02d}" for i in range(20)]
    factors = _factor_panel(dates, tickers)
    config = {"factor_directions": {"short_term_reversal": 1, "idiosyncratic_vol": -1, "realized_vol": -1, "week_52_high": -1}}
    scenario = {"week_52_high_weight": 0.0}
    first = build_factor_variant(factors, config, scenario)
    changed = factors.copy()
    changed["week_52_high"] *= -100.0
    second = build_factor_variant(changed, config, scenario)

    pd.testing.assert_series_equal(first, second)


def test_v5_experiment_smoke_writes_selected_candidate(tmp_path) -> None:
    dates = pd.bdate_range("2023-01-02", periods=45)
    tickers = [f"T{i:02d}" for i in range(20)]
    factors = _factor_panel(dates, tickers)
    factor_path = tmp_path / "factors.parquet"
    factors.to_parquet(factor_path)
    index = factors.index
    returns = np.tile(np.linspace(-0.01, 0.01, len(tickers)), len(dates)) + np.repeat(np.sin(np.arange(len(dates))) * 0.001, len(tickers))
    prices = pd.DataFrame(
        {
            "adj_close": 100.0 * np.cumprod(1.0 + returns.reshape(len(dates), len(tickers)), axis=0).reshape(-1),
            "volume": 1_000_000.0,
            "return_1d": returns,
        },
        index=index,
    )
    price_path = tmp_path / "prices.parquet"
    prices.to_parquet(price_path)
    sector_path = tmp_path / "sectors.csv"
    pd.DataFrame({"symbol": tickers, "sector": ["Tech" if i % 2 == 0 else "Health" for i in range(len(tickers))]}).to_csv(sector_path, index=False)
    output = tmp_path / "out"
    config = {
        "factor_file": str(factor_path),
        "price_file": str(price_path),
        "sector_file": str(sector_path),
        "output_dir": str(output),
        "portfolio_size_usd": 1_000_000,
        "linear_cost_bps": 5.0,
        "impact_coefficient": 0.1,
        "borrow_cost_bps_annual": 50.0,
        "beta_window": 20,
        "adv_window": 5,
        "n_quantiles": 5,
        "factor_directions": {"short_term_reversal": 1, "idiosyncratic_vol": -1, "realized_vol": -1, "week_52_high": -1},
        "experiments": [
            {"name": "baseline_keep_week52", "week_52_high_weight": 1.0, "turnover_penalty": 0.0, "no_trade_band_bps": 0.0},
            {"name": "drop_week52_cost_aware", "week_52_high_weight": 0.0, "turnover_penalty": 4.0, "no_trade_band_bps": 5.0},
        ],
    }

    summary = run_v5_experiments(config, output)

    assert set(summary["scenario"]) == {"baseline_keep_week52", "drop_week52_cost_aware"}
    assert (output / "v5_experiment_summary.csv").exists()
    assert (output / "v5_experiment_report.md").exists()
    assert (output / "v5_selected_weights.parquet").exists()
    manifest = json.loads((output / "v5_experiment_manifest.json").read_text(encoding="utf-8"))
    assert manifest["factor_file"] == "<FACTOR_FILE>"
    assert manifest["price_file"] == "<PRICE_FILE>"
    assert manifest["sector_file"] == "<SECTOR_FILE>"
    assert manifest["config"]["output_dir"] == "<OUTPUT_DIR>"
