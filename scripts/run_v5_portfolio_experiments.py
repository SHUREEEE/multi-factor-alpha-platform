"""Run V5 factor/portfolio-construction experiments on realized stock returns."""

from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime, timezone

UTC = timezone.utc
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.backtest.pnl import compute_metrics, compute_pnl
from src.portfolio.v5 import V5OptimizationConfig, optimize_cost_aware_weights
from scripts.manifest_utils import portable_manifest_path


FACTOR_NAMES = ["short_term_reversal", "idiosyncratic_vol", "realized_vol", "week_52_high"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run cost-aware V5 portfolio experiments.")
    parser.add_argument("--config", type=Path, default=PROJECT_ROOT / "config" / "v5_portfolio_experiments.yaml")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--start-date")
    parser.add_argument("--end-date")
    args = parser.parse_args(argv)

    config = _read_config(args.config)
    output = args.output or _project_path(config["output_dir"])
    run_v5_experiments(config, output, start_date=args.start_date, end_date=args.end_date)
    print(f"Saved V5 experiment pack to {output}")
    return 0


def run_v5_experiments(
    config: dict[str, object],
    output_dir: Path,
    *,
    start_date: str | None = None,
    end_date: str | None = None,
) -> pd.DataFrame:
    """Run every configured V5 scenario and write reproducible artifacts."""
    factor_path = _project_path(str(config["factor_file"]))
    price_path = _project_path(str(config["price_file"]))
    sector_path = _project_path(str(config["sector_file"]))
    factors = _load_panel(factor_path, FACTOR_NAMES + ["momentum_12_1"])
    prices_long = _load_panel(price_path, ["adj_close", "volume", "return_1d"])
    factors = _filter_dates(factors, start_date, end_date)
    prices_long = _filter_dates(prices_long, start_date, end_date)

    returns = prices_long["return_1d"].unstack("ticker").sort_index().astype(float)
    adj_close = prices_long["adj_close"].unstack("ticker").sort_index().astype(float)
    dollar_volume = (prices_long["adj_close"] * prices_long["volume"]).unstack("ticker").sort_index().astype(float)
    common_dates = factors.index.get_level_values("date").unique().intersection(returns.index)
    returns = returns.reindex(common_dates)
    adj_close = adj_close.reindex(common_dates)
    dollar_volume = dollar_volume.reindex(common_dates)
    factors = factors.loc[factors.index.get_level_values("date").isin(common_dates)]

    sectors = _load_sectors(sector_path, returns.columns)
    betas = _rolling_betas(returns, int(config.get("beta_window", 60)))
    adv = dollar_volume.rolling(int(config.get("adv_window", 20)), min_periods=5).mean().shift(1)
    sigma = returns.rolling(20, min_periods=5).std().shift(1)

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, object]] = []
    daily_frames: list[pd.DataFrame] = []
    candidate_weights: dict[str, pd.DataFrame] = {}
    for experiment in config["experiments"]:
        scenario = dict(experiment)
        name = str(scenario["name"])
        composite = build_factor_variant(factors, config, scenario)
        raw_weights = build_raw_quantile_weights(composite, int(config.get("n_quantiles", 10)))
        raw_weights = raw_weights.reindex(index=returns.index, columns=returns.columns, fill_value=0.0)
        optimized, optimizer_diagnostics = _optimize_panel(raw_weights, sectors, betas, adv, config, scenario)
        daily, summary = _evaluate_portfolio(optimized, returns, adj_close, adv, sigma, config)
        summary.update(
            {
                "scenario": name,
                "week_52_high_weight": float(scenario.get("week_52_high_weight", 1.0)),
                "orthogonalized_week_52_high": bool(scenario.get("orthogonalize_week_52_high_to_momentum", False)),
                "turnover_penalty": float(scenario.get("turnover_penalty", 0.0)),
                "no_trade_band_bps": float(scenario.get("no_trade_band_bps", 0.0)),
                "neutralization_strength": float(scenario.get("neutralization_strength", 1.0)),
                "beta_neutralization_strength": float(scenario.get("beta_neutralization_strength", 1.0)),
                "average_abs_beta_exposure": float(optimizer_diagnostics["beta_exposure"].abs().mean()),
                "average_max_sector_net": float(optimizer_diagnostics["max_sector_net"].mean()),
            }
        )
        rows.append(summary)
        daily_frames.append(daily.assign(scenario=name).reset_index())
        candidate_weights[name] = optimized

    summary_frame = pd.DataFrame(rows)
    summary_frame = _add_acceptance_columns(summary_frame)
    selected = _select_candidate(summary_frame)
    selected_name = str(selected["scenario"])
    summary_frame.to_csv(output_dir / "v5_experiment_summary.csv", index=False)
    pd.concat(daily_frames, ignore_index=True).to_parquet(output_dir / "v5_daily_results.parquet", index=False)
    candidate_weights[selected_name].stack().rename("weight").reset_index().to_parquet(
        output_dir / "v5_selected_weights.parquet", index=False
    )
    manifest = _manifest(config, factor_path, price_path, sector_path, selected)
    (output_dir / "v5_experiment_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True), encoding="utf-8")
    (output_dir / "v5_experiment_report.md").write_text(_render_report(summary_frame, selected), encoding="utf-8")
    return summary_frame


def build_factor_variant(
    factors: pd.DataFrame,
    config: dict[str, object],
    scenario: dict[str, object],
) -> pd.Series:
    """Build one weighted, sign-adjusted composite factor variant."""
    directions = {str(k): float(v) for k, v in dict(config["factor_directions"]).items()}
    adjusted = pd.DataFrame(index=factors.index)
    for name in FACTOR_NAMES:
        adjusted[name] = _daily_zscore(factors[name].astype(float) * directions[name])
    momentum = _daily_zscore(factors["momentum_12_1"].astype(float))
    if bool(scenario.get("orthogonalize_week_52_high_to_momentum", False)):
        adjusted["week_52_high"] = _daily_orthogonal_residual(adjusted["week_52_high"], momentum)
        adjusted["week_52_high"] = _daily_zscore(adjusted["week_52_high"])
    factor_weights = pd.Series(1.0, index=FACTOR_NAMES)
    factor_weights.loc["week_52_high"] = float(scenario.get("week_52_high_weight", 1.0))
    active = factor_weights[factor_weights.abs() > 0.0]
    weighted = adjusted[active.index].mul(active, axis=1)
    denominator = adjusted[active.index].notna().mul(active.abs(), axis=1).sum(axis=1).replace(0.0, np.nan)
    composite = weighted.sum(axis=1, min_count=1) / denominator
    return _daily_zscore(composite).rename("composite")


def build_raw_quantile_weights(composite: pd.Series, n_quantiles: int = 10) -> pd.DataFrame:
    """Convert a long composite score into daily long/short quantile weights."""
    if n_quantiles < 2:
        raise ValueError("n_quantiles must be at least 2.")
    wide = composite.unstack("ticker").sort_index()
    ranks = wide.rank(axis=1, pct=True, method="first")
    long_mask = ranks > (1.0 - 1.0 / n_quantiles)
    short_mask = ranks <= (1.0 / n_quantiles)
    long_counts = long_mask.sum(axis=1).replace(0, np.nan)
    short_counts = short_mask.sum(axis=1).replace(0, np.nan)
    weights = long_mask.div(long_counts, axis=0).fillna(0.0) - short_mask.div(short_counts, axis=0).fillna(0.0)
    return weights.astype(float)


def _optimize_panel(
    raw_weights: pd.DataFrame,
    sectors: pd.Series,
    betas: pd.DataFrame,
    adv: pd.DataFrame,
    global_config: dict[str, object],
    scenario: dict[str, object],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    optimizer_config = V5OptimizationConfig(
        turnover_penalty=float(scenario.get("turnover_penalty", 0.0)),
        no_trade_band_bps=float(scenario.get("no_trade_band_bps", 0.0)),
        linear_cost_bps=float(global_config.get("linear_cost_bps", 5.0)),
        impact_coefficient=float(global_config.get("impact_coefficient", 0.10)),
        neutralization_strength=float(scenario.get("neutralization_strength", 1.0)),
        beta_neutralization_strength=float(scenario.get("beta_neutralization_strength", 1.0)),
        sector_net_cap=float(scenario.get("sector_net_cap", 0.10)),
    )
    prior = pd.Series(0.0, index=raw_weights.columns)
    weight_rows = []
    diagnostics = []
    for date, raw in raw_weights.iterrows():
        optimized, row = optimize_cost_aware_weights(
            raw,
            prior,
            sectors,
            betas.reindex(index=[date], columns=raw_weights.columns).iloc[0],
            adv.reindex(index=[date], columns=raw_weights.columns).iloc[0],
            config=optimizer_config,
        )
        weight_rows.append(optimized)
        diagnostics.append({"date": date, **row})
        prior = optimized
    weights = pd.DataFrame(weight_rows, index=raw_weights.index, columns=raw_weights.columns)
    return weights, pd.DataFrame(diagnostics).set_index("date")


def _evaluate_portfolio(
    weights: pd.DataFrame,
    returns: pd.DataFrame,
    prices: pd.DataFrame,
    adv: pd.DataFrame,
    sigma: pd.DataFrame,
    config: dict[str, object],
) -> tuple[pd.DataFrame, dict[str, float]]:
    gross_pnl = compute_pnl(weights, returns).rename("gross_pnl")
    trades = weights.diff().fillna(weights)
    abs_trade = trades.abs()
    linear = abs_trade * (float(config.get("linear_cost_bps", 5.0)) / 10_000.0)
    portfolio_size = float(config.get("portfolio_size_usd", 25_000_000.0))
    participation = (abs_trade * portfolio_size).div(adv.replace(0.0, np.nan))
    impact = float(config.get("impact_coefficient", 0.10)) * sigma * abs_trade * np.sqrt(participation.clip(lower=0.0))
    transaction_cost = (linear + impact.replace([np.inf, -np.inf], np.nan).fillna(0.0)).sum(axis=1).shift(1).fillna(0.0)
    short_gross = -weights.clip(upper=0.0).sum(axis=1)
    borrow_cost = short_gross * (float(config.get("borrow_cost_bps_annual", 50.0)) / 10_000.0 / 252.0)
    borrow_cost = borrow_cost.shift(1).fillna(0.0)
    net_pnl = (gross_pnl - transaction_cost - borrow_cost).rename("net_pnl")
    turnover = trades.abs().sum(axis=1) * 0.5
    daily = pd.DataFrame(
        {
            "gross_pnl": gross_pnl,
            "transaction_cost": transaction_cost,
            "borrow_cost_proxy": borrow_cost,
            "net_pnl": net_pnl,
            "one_way_turnover": turnover,
        }
    )
    gross_metrics = compute_metrics(gross_pnl)
    net_metrics = compute_metrics(net_pnl)
    return daily, {
        "gross_sharpe": float(gross_metrics["sharpe"]),
        "net_sharpe": float(net_metrics["sharpe"]),
        "gross_annual_return": float(gross_metrics["annual_return"]),
        "net_annual_return": float(net_metrics["annual_return"]),
        "net_max_drawdown": -float(net_metrics["max_drawdown"]),
        "annual_turnover_x": float(turnover.mean() * 252.0),
        "gross_pnl_sum": float(gross_pnl.sum()),
        "net_pnl_sum": float(net_pnl.sum()),
        "implementation_drag": float((transaction_cost + borrow_cost).sum()),
        "transaction_cost_sum": float(transaction_cost.sum()),
        "borrow_cost_proxy_sum": float(borrow_cost.sum()),
        "n_days": int(len(daily)),
    }


def _add_acceptance_columns(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    baseline = result[result["scenario"] == "baseline_keep_week52"]
    if baseline.empty:
        raise ValueError("V5 experiments require baseline_keep_week52.")
    base = baseline.iloc[0]
    result["net_sharpe_improves"] = result["net_sharpe"] > float(base["net_sharpe"])
    result["turnover_improves"] = result["annual_turnover_x"] < float(base["annual_turnover_x"])
    result["drag_improves"] = result["implementation_drag"] < float(base["implementation_drag"])
    result["drawdown_preserved"] = result["net_max_drawdown"] >= float(base["net_max_drawdown"]) - 0.05
    result["beta_preserved"] = result["average_abs_beta_exposure"] <= max(
        float(base["average_abs_beta_exposure"]), 0.20
    )
    result["sector_preserved"] = result["average_max_sector_net"] <= max(
        float(base["average_max_sector_net"]) + 0.025, 0.10
    )
    result["acceptance_pass"] = result[
        [
            "net_sharpe_improves",
            "turnover_improves",
            "drag_improves",
            "drawdown_preserved",
            "beta_preserved",
            "sector_preserved",
        ]
    ].all(axis=1)
    result.loc[result["scenario"] == "baseline_keep_week52", "acceptance_pass"] = False
    return result


def _select_candidate(frame: pd.DataFrame) -> pd.Series:
    eligible = frame[frame["acceptance_pass"]].copy()
    pool = eligible if not eligible.empty else frame[frame["scenario"] != "baseline_keep_week52"].copy()
    return pool.sort_values(["net_sharpe", "annual_turnover_x"], ascending=[False, True]).iloc[0]


def _daily_zscore(series: pd.Series) -> pd.Series:
    grouped = series.groupby(level="date")
    mean = grouped.transform("mean")
    std = grouped.transform(lambda values: values.std(ddof=0)).replace(0.0, np.nan)
    return (series - mean) / std


def _daily_orthogonal_residual(target: pd.Series, control: pd.Series) -> pd.Series:
    paired = pd.concat({"target": target, "control": control}, axis=1)
    target_centered = paired["target"] - paired["target"].groupby(level="date").transform("mean")
    control_centered = paired["control"] - paired["control"].groupby(level="date").transform("mean")
    numerator = (target_centered * control_centered).groupby(level="date").transform("sum")
    denominator = control_centered.pow(2).groupby(level="date").transform("sum").replace(0.0, np.nan)
    return target_centered - (numerator / denominator).fillna(0.0) * control_centered


def _rolling_betas(returns: pd.DataFrame, window: int) -> pd.DataFrame:
    market = returns.mean(axis=1, skipna=True)
    covariance = returns.rolling(window, min_periods=max(10, window // 3)).cov(market)
    variance = market.rolling(window, min_periods=max(10, window // 3)).var().replace(0.0, np.nan)
    return covariance.div(variance, axis=0).shift(1).replace([np.inf, -np.inf], np.nan).fillna(0.0)


def _load_panel(path: Path, columns: list[str]) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(path)
    frame = pd.read_parquet(path, columns=columns)
    if not isinstance(frame.index, pd.MultiIndex):
        raise ValueError(f"{path} must use MultiIndex(date, ticker).")
    frame.index = frame.index.set_names(["date", "ticker"])
    return frame.sort_index()


def _load_sectors(path: Path, symbols: pd.Index) -> pd.Series:
    frame = pd.read_csv(path)
    symbol_column = "symbol" if "symbol" in frame.columns else frame.columns[0]
    sector_column = "sector" if "sector" in frame.columns else frame.columns[-1]
    return frame.set_index(symbol_column)[sector_column].reindex(symbols).fillna("Unknown").astype(str)


def _filter_dates(frame: pd.DataFrame, start_date: str | None, end_date: str | None) -> pd.DataFrame:
    dates = frame.index.get_level_values("date")
    mask = pd.Series(True, index=frame.index)
    if start_date is not None:
        mask &= dates >= pd.Timestamp(start_date)
    if end_date is not None:
        mask &= dates <= pd.Timestamp(end_date)
    return frame.loc[mask.to_numpy()]


def _read_config(path: Path) -> dict[str, object]:
    if not path.exists():
        raise FileNotFoundError(path)
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("experiments"), list):
        raise ValueError("V5 config must contain an experiments list.")
    return data


def _project_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path


def _manifest(
    config: dict[str, object],
    factor_path: Path,
    price_path: Path,
    sector_path: Path,
    selected: pd.Series,
) -> dict[str, object]:
    manifest_config = dict(config)
    manifest_config["factor_file"] = portable_manifest_path(factor_path, PROJECT_ROOT, "FACTOR_FILE")
    manifest_config["price_file"] = portable_manifest_path(price_path, PROJECT_ROOT, "PRICE_FILE")
    manifest_config["sector_file"] = portable_manifest_path(sector_path, PROJECT_ROOT, "SECTOR_FILE")
    if "output_dir" in manifest_config:
        output_path = _project_path(str(manifest_config["output_dir"]))
        manifest_config["output_dir"] = portable_manifest_path(output_path, PROJECT_ROOT, "OUTPUT_DIR")
    return {
        "workflow": "v5_portfolio_experiments",
        "generated_at_utc": datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "factor_file": portable_manifest_path(factor_path, PROJECT_ROOT, "FACTOR_FILE"),
        "factor_file_sha256": _sha256(factor_path),
        "price_file": portable_manifest_path(price_path, PROJECT_ROOT, "PRICE_FILE"),
        "price_file_sha256": _sha256(price_path),
        "sector_file": portable_manifest_path(sector_path, PROJECT_ROOT, "SECTOR_FILE"),
        "sector_file_sha256": _sha256(sector_path),
        "selected_scenario": str(selected["scenario"]),
        "selected_acceptance_pass": bool(selected["acceptance_pass"]),
        "borrow_cost_mode": "historical_proxy",
        "live_readiness_claim": False,
        "config": manifest_config,
    }


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _render_report(frame: pd.DataFrame, selected: pd.Series) -> str:
    columns = [
        "scenario",
        "net_sharpe",
        "net_annual_return",
        "net_max_drawdown",
        "annual_turnover_x",
        "implementation_drag",
        "average_abs_beta_exposure",
        "average_max_sector_net",
        "acceptance_pass",
    ]
    lines = [
        "# V5 Portfolio Construction Experiments",
        "",
        "## Scope",
        "",
        "- Uses realized stock `return_1d` with T+1 weight alignment.",
        "- Includes linear trading cost, square-root impact proxy, and historical borrow-cost proxy.",
        "- Compares keep/drop/half-weight/orthogonalized `week_52_high` variants.",
        "- This is research evidence, not a live-readiness claim; real historical PB borrow is not available.",
        "",
        "## Selected Candidate",
        "",
        f"- Scenario: `{selected['scenario']}`",
        f"- Net Sharpe: {float(selected['net_sharpe']):.4f}",
        f"- Annual turnover: {float(selected['annual_turnover_x']):.2f}x",
        f"- Implementation drag: {float(selected['implementation_drag']):.4f}",
        f"- Acceptance pass: `{bool(selected['acceptance_pass'])}`",
        "",
        "## Comparison",
        "",
        _markdown_table(frame[columns]),
        "",
        "## Interpretation",
        "",
        "The candidate is promoted only when net Sharpe, turnover, implementation drag, and drawdown preservation pass versus the baseline. A better no-cost result alone is insufficient.",
        "",
    ]
    return "\n".join(lines)


def _markdown_table(frame: pd.DataFrame) -> str:
    headers = list(frame.columns)
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    for _, row in frame.iterrows():
        values = []
        for column in headers:
            value = row[column]
            values.append(f"{value:.4f}" if isinstance(value, (float, np.floating)) else str(value))
        lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
