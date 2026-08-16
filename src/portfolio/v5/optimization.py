"""Cost-aware portfolio construction primitives for V5 research.

The optimizer is a deterministic proximal update. It shrinks target trades by
their explicit linear-cost hurdle, scales them by an impact proxy, applies a
no-trade band, and blends toward sector/beta-neutral books. This keeps the V5
experiment reproducible without changing the production-oriented V4 solver.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from src.portfolio.v4.optimization import solve_sector_net_weights


@dataclass(frozen=True)
class V5OptimizationConfig:
    """Parameters for one V5 optimizer experiment."""

    turnover_penalty: float = 8.0
    no_trade_band_bps: float = 10.0
    linear_cost_bps: float = 5.0
    impact_coefficient: float = 0.10
    neutralization_strength: float = 0.75
    beta_neutralization_strength: float = 0.50
    sector_net_cap: float = 0.10
    gross_target: float = 2.0


def optimize_cost_aware_weights(
    raw_weights: pd.Series,
    prior_weights: pd.Series,
    sectors: pd.Series,
    betas: pd.Series,
    liquidity_scale: pd.Series | None = None,
    *,
    config: V5OptimizationConfig,
) -> tuple[pd.Series, dict[str, float]]:
    """Return a cost-aware long-short book and one-step diagnostics."""
    _validate_config(config)
    symbols = raw_weights.index.union(prior_weights.index)
    raw = raw_weights.reindex(symbols).fillna(0.0).astype(float)
    prior = prior_weights.reindex(symbols).fillna(0.0).astype(float)
    sector_map = sectors.reindex(symbols).fillna("Unknown").astype(str)
    beta = betas.reindex(symbols).fillna(0.0).astype(float)
    liquidity = _normalized_liquidity(liquidity_scale, symbols)

    desired_trade = raw - prior
    band = float(config.no_trade_band_bps) / 10_000.0
    desired_trade = desired_trade.where(desired_trade.abs() >= band, 0.0)

    cost_hurdle = (float(config.linear_cost_bps) / 10_000.0) * (1.0 + float(config.turnover_penalty))
    shrunk_trade = np.sign(desired_trade) * (desired_trade.abs() - cost_hurdle).clip(lower=0.0)
    impact_scale = 1.0 + float(config.impact_coefficient) / np.sqrt(liquidity.clip(lower=1e-6))
    candidate = prior + shrunk_trade / impact_scale
    candidate = _normalize_book(candidate, config.gross_target)

    candidate = _blend_sector_neutral(candidate, sector_map, config)
    candidate = _blend_beta_neutral(candidate, beta, config)
    candidate = _normalize_book(candidate, config.gross_target)

    trade = candidate - prior
    diagnostics = {
        "one_way_turnover": float(trade.abs().sum() * 0.5),
        "gross": float(candidate.abs().sum()),
        "net": float(candidate.sum()),
        "beta_exposure": float(candidate.dot(beta)),
        "max_sector_net": _max_sector_net(candidate, sector_map),
        "cost_hurdle_weight": float(cost_hurdle),
    }
    return candidate, diagnostics


def _validate_config(config: V5OptimizationConfig) -> None:
    non_negative = {
        "turnover_penalty": config.turnover_penalty,
        "no_trade_band_bps": config.no_trade_band_bps,
        "linear_cost_bps": config.linear_cost_bps,
        "impact_coefficient": config.impact_coefficient,
        "sector_net_cap": config.sector_net_cap,
    }
    bad = [name for name, value in non_negative.items() if float(value) < 0.0]
    if bad:
        raise ValueError(f"V5 optimizer parameters must be non-negative: {bad}")
    for name, value in {
        "neutralization_strength": config.neutralization_strength,
        "beta_neutralization_strength": config.beta_neutralization_strength,
    }.items():
        if not 0.0 <= float(value) <= 1.0:
            raise ValueError(f"{name} must be in [0, 1].")
    if float(config.gross_target) <= 0.0:
        raise ValueError("gross_target must be positive.")


def _normalized_liquidity(liquidity_scale: pd.Series | None, symbols: pd.Index) -> pd.Series:
    if liquidity_scale is None:
        return pd.Series(1.0, index=symbols)
    clean = liquidity_scale.reindex(symbols).replace([np.inf, -np.inf], np.nan).astype(float)
    positive = clean[clean > 0.0]
    median = float(positive.median()) if not positive.empty else 1.0
    return (clean.fillna(median).clip(lower=median * 0.01) / median).clip(lower=0.01, upper=100.0)


def _normalize_book(weights: pd.Series, gross_target: float) -> pd.Series:
    clean = weights.replace([np.inf, -np.inf], np.nan).fillna(0.0).astype(float)
    side_target = float(gross_target) / 2.0
    long = clean.clip(lower=0.0)
    short = -clean.clip(upper=0.0)
    if float(long.sum()) > 0.0:
        long = long / float(long.sum()) * side_target
    if float(short.sum()) > 0.0:
        short = short / float(short.sum()) * side_target
    return long - short


def _blend_sector_neutral(
    weights: pd.Series,
    sectors: pd.Series,
    config: V5OptimizationConfig,
) -> pd.Series:
    strength = float(config.neutralization_strength)
    if strength <= 0.0:
        return weights
    try:
        constrained = solve_sector_net_weights(
            weights,
            sectors,
            sector_net_cap=float(config.sector_net_cap),
            gross_target=float(config.gross_target),
        )
    except ValueError:
        return weights
    return weights * (1.0 - strength) + constrained * strength


def _blend_beta_neutral(
    weights: pd.Series,
    betas: pd.Series,
    config: V5OptimizationConfig,
) -> pd.Series:
    strength = float(config.beta_neutralization_strength)
    centered_betas = betas - float(betas.mean())
    denominator = float(centered_betas.dot(centered_betas))
    if strength <= 0.0 or denominator <= 1e-12:
        return weights
    projection = float(weights.dot(centered_betas)) / denominator
    return weights - strength * projection * centered_betas


def _max_sector_net(weights: pd.Series, sectors: pd.Series) -> float:
    exposure = weights.groupby(sectors.reindex(weights.index).fillna("Unknown")).sum()
    return float(exposure.abs().max()) if not exposure.empty else 0.0
