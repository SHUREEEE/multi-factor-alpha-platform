"""Tests for V5 cost-aware portfolio construction."""

from __future__ import annotations

import pandas as pd

from src.portfolio.v5 import V5OptimizationConfig, optimize_cost_aware_weights


def _inputs():
    symbols = pd.Index(["A", "B", "C", "D"])
    raw = pd.Series([0.7, 0.3, -0.7, -0.3], index=symbols)
    prior = pd.Series([0.3, 0.7, -0.3, -0.7], index=symbols)
    sectors = pd.Series({"A": "Tech", "B": "Health", "C": "Tech", "D": "Health"})
    betas = pd.Series({"A": 1.2, "B": 0.8, "C": 1.1, "D": 0.9})
    liquidity = pd.Series(1.0, index=symbols)
    return raw, prior, sectors, betas, liquidity


def test_turnover_penalty_reduces_one_way_turnover() -> None:
    raw, prior, sectors, betas, liquidity = _inputs()
    low, low_diag = optimize_cost_aware_weights(
        raw,
        prior,
        sectors,
        betas,
        liquidity,
        config=V5OptimizationConfig(turnover_penalty=0.0, neutralization_strength=0.0, beta_neutralization_strength=0.0),
    )
    high, high_diag = optimize_cost_aware_weights(
        raw,
        prior,
        sectors,
        betas,
        liquidity,
        config=V5OptimizationConfig(turnover_penalty=20.0, neutralization_strength=0.0, beta_neutralization_strength=0.0),
    )

    assert high_diag["one_way_turnover"] < low_diag["one_way_turnover"]
    assert abs(float(low.abs().sum()) - 2.0) < 1e-12
    assert abs(float(high.abs().sum()) - 2.0) < 1e-12


def test_no_trade_band_keeps_small_target_change() -> None:
    raw, prior, sectors, betas, liquidity = _inputs()
    raw = prior + pd.Series([0.0002, -0.0002, -0.0002, 0.0002], index=prior.index)
    result, diagnostics = optimize_cost_aware_weights(
        raw,
        prior,
        sectors,
        betas,
        liquidity,
        config=V5OptimizationConfig(
            no_trade_band_bps=5.0,
            linear_cost_bps=0.0,
            impact_coefficient=0.0,
            neutralization_strength=0.0,
            beta_neutralization_strength=0.0,
        ),
    )

    pd.testing.assert_series_equal(result, prior.astype(float))
    assert diagnostics["one_way_turnover"] == 0.0


def test_sector_neutralization_strength_reduces_sector_net() -> None:
    symbols = pd.Index(["A", "B", "C", "D"])
    raw = pd.Series([0.8, 0.2, -0.2, -0.8], index=symbols)
    prior = pd.Series(0.0, index=symbols)
    sectors = pd.Series({"A": "Tech", "B": "Health", "C": "Tech", "D": "Health"})
    betas = pd.Series(0.0, index=symbols)
    weak, weak_diag = optimize_cost_aware_weights(
        raw,
        prior,
        sectors,
        betas,
        config=V5OptimizationConfig(linear_cost_bps=0.0, impact_coefficient=0.0, neutralization_strength=0.0),
    )
    strong, strong_diag = optimize_cost_aware_weights(
        raw,
        prior,
        sectors,
        betas,
        config=V5OptimizationConfig(
            linear_cost_bps=0.0,
            impact_coefficient=0.0,
            neutralization_strength=1.0,
            sector_net_cap=0.10,
        ),
    )

    assert strong_diag["max_sector_net"] < weak_diag["max_sector_net"]
    assert abs(float(strong.abs().sum()) - 2.0) < 1e-12
    assert abs(float(weak.abs().sum()) - 2.0) < 1e-12
