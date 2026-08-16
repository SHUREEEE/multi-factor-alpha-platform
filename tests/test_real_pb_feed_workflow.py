"""Tests for strict real-source PB ingestion and launch evidence."""

from __future__ import annotations

import json

import pandas as pd
import pytest

from scripts.ingest_pb_borrow_feed import ingest_pb_feed, validate_ingestion_manifest
from scripts.run_real_pb_launch_evidence import build_real_pb_launch_evidence
from src.portfolio.v4.borrow import BorrowFeedSchemaError
from src.portfolio.v5.pb_feed import validate_real_pb_feed


def _mapping(path) -> None:
    path.write_text(
        "\n".join(
            [
                "columns:",
                "  date: business_date",
                "  symbol: ticker",
                "  locate_available_shares: available_shares",
                "  borrow_rate_bps: borrow_fee_pct",
                "  utilization_pct: utilization_percent",
                "  htb_flag: hard_to_borrow",
                "  feed_timestamp_utc: published_at_utc",
                "units:",
                "  borrow_rate: percent",
                "  utilization: percent",
            ]
        ),
        encoding="utf-8",
    )


def _vendor_feed(symbols: list[str]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "business_date": ["2024-01-03"] * len(symbols),
            "ticker": symbols,
            "available_shares": [100_000.0] * len(symbols),
            "borrow_fee_pct": [1.25] * len(symbols),
            "utilization_percent": [20.0] * len(symbols),
            "hard_to_borrow": [False] * len(symbols),
            "published_at_utc": ["2024-01-03T20:00:00Z"] * len(symbols),
        }
    )


def test_ingestion_normalizes_units_and_requires_attestation(tmp_path) -> None:
    source = tmp_path / "vendor.csv"
    mapping = tmp_path / "mapping.yaml"
    output = tmp_path / "canonical.parquet"
    manifest = tmp_path / "manifest.json"
    _vendor_feed(["aaa"]).to_csv(source, index=False)
    _mapping(mapping)
    ingest_pb_feed(source, mapping, output, manifest, source_name="Example PB", real_source_attested=False)
    canonical = pd.read_parquet(output)

    assert canonical.loc[0, "borrow_rate_bps"] == 125.0
    assert canonical.loc[0, "utilization_pct"] == 0.20
    validation = validate_ingestion_manifest(manifest, output)
    assert not validation["pass_fail"]
    assert "REAL_SOURCE_NOT_ATTESTED" in validation["failures"]


def test_strict_feed_rejects_negative_locates() -> None:
    feed = pd.DataFrame(
        {
            "date": ["2024-01-03"],
            "symbol": ["AAA"],
            "locate_available_shares": [-1.0],
            "borrow_rate_bps": [100.0],
            "utilization_pct": [0.2],
            "htb_flag": [False],
            "feed_timestamp_utc": ["2024-01-03T20:00:00Z"],
        }
    )
    with pytest.raises(BorrowFeedSchemaError, match="non-negative"):
        validate_real_pb_feed(feed, asof="2024-01-03")


def test_attested_real_feed_can_complete_strict_dry_run(tmp_path) -> None:
    source = tmp_path / "vendor.csv"
    mapping = tmp_path / "mapping.yaml"
    canonical = tmp_path / "canonical.parquet"
    manifest = tmp_path / "manifest.json"
    _vendor_feed(["CCC", "DDD"]).to_csv(source, index=False)
    _mapping(mapping)
    ingest_pb_feed(source, mapping, canonical, manifest, source_name="Example PB", real_source_attested=True)
    config = tmp_path / "v4.yaml"
    config.write_text("turnover_penalty: 20.0\nno_trade_band_bps: 300.0\nsector_net_cap: 0.10\n", encoding="utf-8")
    v3_cache = _tiny_v3_cache(tmp_path)
    output = tmp_path / "out"

    report = build_real_pb_launch_evidence(
        asof="2024-01-03",
        config_path=config,
        output_dir=output,
        borrow_feed_path=canonical,
        ingestion_manifest_path=manifest,
        v3_cache_dir=v3_cache,
    )

    assert report["status"] == "READY"
    assert report["real_source_attested"] is True
    assert report["dry_run_exit_code"] == 0
    assert json.loads((output / "v4_pb_live_dry_run_manifest.json").read_text(encoding="utf-8"))["status"] == "PASS"


def _tiny_v3_cache(tmp_path):
    cache = tmp_path / "v3"
    cache.mkdir()
    dates = pd.bdate_range("2024-01-02", periods=2, name="date")
    weights = pd.DataFrame(
        {"AAA": [0.5, 0.6], "BBB": [0.5, 0.4], "CCC": [-0.5, -0.4], "DDD": [-0.5, -0.6]},
        index=dates,
    )
    weights.to_parquet(cache / "v3_weights.parquet")
    pd.DataFrame(
        {"symbol": ["AAA", "BBB", "CCC", "DDD"], "sector": ["Tech", "Health", "Tech", "Health"]}
    ).to_csv(cache / "v3_sector_map.csv", index=False)
    return cache
