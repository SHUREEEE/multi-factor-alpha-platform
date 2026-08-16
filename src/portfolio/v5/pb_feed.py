"""Strict PB feed checks used by the real-source launch workflow."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from scripts.ingest_pb_borrow_feed import validate_ingestion_manifest
from src.portfolio.v4.borrow import BorrowFeedSchemaError, validate_pb_borrow_feed_schema


def validate_real_pb_feed(
    feed: pd.DataFrame,
    *,
    asof: str | pd.Timestamp,
) -> pd.DataFrame:
    """Validate canonical schema plus strict ranges and temporal consistency."""
    normalized = validate_pb_borrow_feed_schema(feed)
    normalized = normalized.copy()
    try:
        normalized["date"] = pd.to_datetime(normalized["date"]).dt.normalize()
    except Exception as exc:  # pragma: no cover
        raise BorrowFeedSchemaError("borrow_feed column date must be date-like.") from exc
    normalized["symbol"] = normalized["symbol"].astype(str).str.strip().str.upper()
    if normalized["date"].isna().any():
        raise BorrowFeedSchemaError("borrow_feed column date contains null values.")
    if (normalized["symbol"] == "").any():
        raise BorrowFeedSchemaError("borrow_feed column symbol contains blank values.")
    if (normalized["locate_available_shares"] < 0.0).any():
        raise BorrowFeedSchemaError("locate_available_shares must be non-negative.")
    if (normalized["borrow_rate_bps"] < 0.0).any():
        raise BorrowFeedSchemaError("borrow_rate_bps must be non-negative.")
    if ((normalized["utilization_pct"] < 0.0) | (normalized["utilization_pct"] > 1.0)).any():
        raise BorrowFeedSchemaError("utilization_pct must be in [0, 1].")
    asof_date = pd.Timestamp(asof).normalize()
    if (normalized["date"] > asof_date).any():
        raise BorrowFeedSchemaError("borrow_feed contains future business dates.")
    published_date = normalized["feed_timestamp_utc"].dt.tz_convert(None).dt.normalize()
    if (published_date > asof_date).any():
        raise BorrowFeedSchemaError("borrow_feed contains future publication timestamps.")
    return normalized


def validate_real_pb_source(
    manifest_path: Path,
    canonical_feed_path: Path,
) -> dict[str, object]:
    """Validate source attestation and canonical file integrity."""
    return validate_ingestion_manifest(manifest_path, canonical_feed_path)
