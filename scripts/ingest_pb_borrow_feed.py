"""Normalize a vendor/PB borrow file into the canonical project contract."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone

UTC = timezone.utc
import hashlib
import json
from pathlib import Path
import sys

import pandas as pd
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.portfolio.v4.borrow import BORROW_REQUIRED_COLUMNS, validate_pb_borrow_feed_schema


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Normalize an external PB borrow feed.")
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--mapping", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--source-name", required=True)
    parser.add_argument("--received-at-utc")
    parser.add_argument(
        "--attest-real-pb-source",
        action="store_true",
        help="Attest that the source came from the named PB/vendor and is not generated test data.",
    )
    args = parser.parse_args(argv)
    try:
        ingest_pb_feed(
            args.source,
            args.mapping,
            args.output,
            args.manifest,
            source_name=args.source_name,
            received_at_utc=args.received_at_utc,
            real_source_attested=bool(args.attest_real_pb_source),
        )
    except (FileNotFoundError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


def ingest_pb_feed(
    source_path: Path,
    mapping_path: Path,
    output_path: Path,
    manifest_path: Path,
    *,
    source_name: str,
    received_at_utc: str | None = None,
    real_source_attested: bool = False,
) -> dict[str, object]:
    """Normalize one vendor feed and write canonical data plus source manifest."""
    source_path = Path(source_path)
    mapping_path = Path(mapping_path)
    output_path = Path(output_path)
    manifest_path = Path(manifest_path)
    if not source_path.exists():
        raise FileNotFoundError(source_path)
    if not mapping_path.exists():
        raise FileNotFoundError(mapping_path)
    if not source_name.strip():
        raise ValueError("source_name must not be blank.")
    mapping = yaml.safe_load(mapping_path.read_text(encoding="utf-8"))
    canonical = validate_pb_borrow_feed_schema(normalize_pb_feed(_read_table(source_path), mapping))
    canonical = canonical.copy()
    canonical["date"] = pd.to_datetime(canonical["date"]).dt.normalize()
    canonical["symbol"] = canonical["symbol"].astype(str).str.strip().str.upper()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.suffix.lower() == ".parquet":
        canonical.to_parquet(output_path, index=False)
    else:
        canonical.to_csv(output_path, index=False)

    received = received_at_utc or datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    received_timestamp = pd.Timestamp(received)
    if received_timestamp.tzinfo is None:
        received_timestamp = received_timestamp.tz_localize("UTC")
    else:
        received_timestamp = received_timestamp.tz_convert("UTC")
    payload = {
        "workflow": "pb_borrow_feed_ingestion",
        "status": "CANONICALIZED",
        "source_name": source_name.strip(),
        "source_file": str(source_path),
        "source_file_sha256": sha256_file(source_path),
        "mapping_file": str(mapping_path),
        "mapping_file_sha256": sha256_file(mapping_path),
        "canonical_file": str(output_path),
        "canonical_file_sha256": sha256_file(output_path),
        "received_at_utc": received_timestamp.isoformat(),
        "real_source_attested": bool(real_source_attested),
        "rows": int(len(canonical)),
        "symbols_count": int(canonical["symbol"].nunique()),
        "date_min": str(canonical["date"].min().date()),
        "date_max": str(canonical["date"].max().date()),
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return payload


def normalize_pb_feed(frame: pd.DataFrame, mapping: dict[str, object]) -> pd.DataFrame:
    """Map vendor columns and normalize units to the canonical PB schema."""
    if not isinstance(mapping, dict) or not isinstance(mapping.get("columns"), dict):
        raise ValueError("mapping must contain a columns mapping.")
    canonical_to_source = {str(k): str(v) for k, v in dict(mapping["columns"]).items()}
    missing_mapping = sorted(BORROW_REQUIRED_COLUMNS - set(canonical_to_source))
    if missing_mapping:
        raise ValueError(f"mapping missing canonical columns: {missing_mapping}")
    missing_source = sorted(set(canonical_to_source.values()) - set(frame.columns))
    if missing_source:
        raise ValueError(f"source feed missing mapped columns: {missing_source}")
    rename = {source: canonical for canonical, source in canonical_to_source.items()}
    output = frame[list(rename)].rename(columns=rename).copy()
    units = dict(mapping.get("units") or {})
    borrow_unit = str(units.get("borrow_rate", "bps")).lower()
    utilization_unit = str(units.get("utilization", "ratio")).lower()
    output["borrow_rate_bps"] = pd.to_numeric(output["borrow_rate_bps"], errors="raise")
    if borrow_unit == "percent":
        output["borrow_rate_bps"] *= 100.0
    elif borrow_unit == "decimal":
        output["borrow_rate_bps"] *= 10_000.0
    elif borrow_unit != "bps":
        raise ValueError("units.borrow_rate must be bps, percent, or decimal.")
    output["utilization_pct"] = pd.to_numeric(output["utilization_pct"], errors="raise")
    if utilization_unit == "percent":
        output["utilization_pct"] /= 100.0
    elif utilization_unit != "ratio":
        raise ValueError("units.utilization must be ratio or percent.")
    return output


def validate_ingestion_manifest(manifest_path: Path, canonical_feed_path: Path) -> dict[str, object]:
    """Validate source attestation and canonical file hash for launch evidence."""
    manifest_path = Path(manifest_path)
    canonical_feed_path = Path(canonical_feed_path)
    if not manifest_path.exists():
        raise FileNotFoundError(manifest_path)
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    failures = []
    if payload.get("status") != "CANONICALIZED":
        failures.append("INGESTION_NOT_CANONICALIZED")
    if payload.get("real_source_attested") is not True:
        failures.append("REAL_SOURCE_NOT_ATTESTED")
    actual_hash = sha256_file(canonical_feed_path)
    if payload.get("canonical_file_sha256") != actual_hash:
        failures.append("CANONICAL_FILE_HASH_MISMATCH")
    return {
        "pass_fail": not failures,
        "failures": failures,
        "real_source_attested": payload.get("real_source_attested") is True,
        "source_name": payload.get("source_name"),
        "canonical_file_sha256": actual_hash,
        "manifest": str(manifest_path),
    }


def _read_table(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".parquet":
        return pd.read_parquet(path)
    return pd.read_csv(path)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


if __name__ == "__main__":
    raise SystemExit(main())
