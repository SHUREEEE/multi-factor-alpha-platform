"""Build strict real-PB launch evidence without accepting un-attested fixtures."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.run_v4_pb_live_dry_run import main as pb_dry_run_main
from scripts.validate_v4_pb_feed import validate_pb_feed_file
from src.portfolio.v4.borrow import BorrowFeedSchemaError
from src.portfolio.v5.pb_feed import validate_real_pb_feed, validate_real_pb_source


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build strict real-PB launch evidence.")
    parser.add_argument("--asof", required=True)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--borrow-feed", required=True, type=Path)
    parser.add_argument("--ingestion-manifest", required=True, type=Path)
    parser.add_argument("--v3-cache-dir", type=Path, default=PROJECT_ROOT / "results" / "pillar5_artifacts")
    parser.add_argument("--max-age-days", type=int, default=1)
    args = parser.parse_args(argv)
    args.output.mkdir(parents=True, exist_ok=True)
    report_path = args.output / "real_pb_launch_evidence.json"
    report = build_real_pb_launch_evidence(
        asof=args.asof,
        config_path=args.config,
        output_dir=args.output,
        borrow_feed_path=args.borrow_feed,
        ingestion_manifest_path=args.ingestion_manifest,
        v3_cache_dir=args.v3_cache_dir,
        max_age_days=args.max_age_days,
    )
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0 if report["status"] == "READY" else 1


def build_real_pb_launch_evidence(
    *,
    asof: str,
    config_path: Path,
    output_dir: Path,
    borrow_feed_path: Path,
    ingestion_manifest_path: Path,
    v3_cache_dir: Path,
    max_age_days: int = 1,
) -> dict[str, object]:
    """Run source, schema, freshness, locate, and V4 dry-run gates."""
    failures: list[str] = []
    source_validation: dict[str, object]
    feed_validation: dict[str, object]
    try:
        source_validation = validate_real_pb_source(ingestion_manifest_path, borrow_feed_path)
        if not bool(source_validation["pass_fail"]):
            failures.extend(str(item) for item in source_validation["failures"])
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        source_validation = {"pass_fail": False, "reason": str(exc)}
        failures.append("PB_SOURCE_MANIFEST_INVALID")

    try:
        feed = _read_table(borrow_feed_path)
        validate_real_pb_feed(feed, asof=asof)
        feed_validation = validate_pb_feed_file(
            borrow_feed_path,
            asof=asof,
            v3_cache_dir=v3_cache_dir,
            max_age_days=max_age_days,
        )
        if not bool(feed_validation["pass_fail"]):
            failures.extend(str(item) for item in feed_validation["failures"])
    except (FileNotFoundError, BorrowFeedSchemaError, RuntimeError, ValueError) as exc:
        feed_validation = {"pass_fail": False, "reason": str(exc)}
        failures.append("PB_FEED_STRICT_VALIDATION_FAIL")

    dry_run_exit: int | None = None
    if not failures:
        dry_run_exit = pb_dry_run_main(
            [
                "--asof",
                asof,
                "--config",
                str(config_path),
                "--output",
                str(output_dir),
                "--borrow-feed",
                str(borrow_feed_path),
                "--v3-cache-dir",
                str(v3_cache_dir),
                "--max-age-days",
                str(max_age_days),
            ]
        )
        if dry_run_exit != 0:
            failures.append("PB_GATED_PIPELINE_DRY_RUN_FAIL")

    return {
        "workflow": "real_pb_launch_evidence",
        "status": "READY" if not failures else "BLOCKED",
        "asof": asof,
        "borrow_feed": str(borrow_feed_path),
        "ingestion_manifest": str(ingestion_manifest_path),
        "source_validation": source_validation,
        "feed_validation": feed_validation,
        "dry_run_exit_code": dry_run_exit,
        "synthetic_borrow_used": False,
        "real_source_attested": bool(source_validation.get("real_source_attested", False)),
        "failures": sorted(set(failures)),
        "reason": "READY" if not failures else ",".join(sorted(set(failures))),
    }


def _read_table(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".parquet":
        return pd.read_parquet(path)
    return pd.read_csv(path)


if __name__ == "__main__":
    raise SystemExit(main())
