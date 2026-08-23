# V4 PB Borrow Feed Contract

Status: INGESTION AND STRICT VALIDATION IMPLEMENTED, REAL EXTERNAL FEED NOT DELIVERED

Operational classification: LIVE FEED PARTIAL. The repository-side ingestion,
validation, and launch gates are implemented, but no genuine external PB feed
has been delivered, so this classification does not authorize live launch.

V4 requires a real PB borrow feed before live launch. The replay path uses synthetic borrow assumptions and must not be interpreted as live PB coverage.

Required schema:

| column | type | required |
| --- | --- | --- |
| `date` | date | yes |
| `symbol` | string | yes |
| `locate_available_shares` | numeric | yes |
| `borrow_rate_bps` | numeric | yes |
| `utilization_pct` | numeric | yes |
| `htb_flag` | boolean-like | yes |
| `feed_timestamp_utc` | timestamp UTC | yes |

Vendor feeds are normalized through
`config/pb_borrow_feed_mapping.example.yaml`. The ingestion command converts
vendor columns and units, writes a canonical CSV/Parquet file, records source
and canonical SHA256 hashes, and requires an explicit real-source attestation:

```powershell
python scripts\ingest_pb_borrow_feed.py --source <vendor_pb_file> --mapping <mapping.yaml> --output data\raw\pb_borrow_current.parquet --manifest results\real_pb_launch_evidence\pb_ingestion_manifest.json --source-name <pb_name> --attest-real-pb-source
```

The attestation flag must never be used for generated, synthetic, or fixture
data.

Validation is implemented by `src.portfolio.v4.borrow.validate_pb_borrow_feed_schema`
and the stricter `src.portfolio.v5.pb_feed` source/range checks. Schema failure
raises `BorrowFeedSchemaError`. The standalone validator can be run before a
pipeline dry-run:

```powershell
python scripts\validate_v4_pb_feed.py --asof 2026-05-30 --borrow-feed <pb_borrow_feed.csv> --v3-cache-dir results\pillar5_artifacts --output results\v4_artifacts\pb_borrow_validation.json
```

The validator checks schema, feed freshness, zero locates for required active shorts, and missing required active shorts. It exits 0 on pass, 1 on validation failure, and 2 on argument error.

Dry-run command:

```powershell
python scripts\run_v4_pipeline.py --asof 2026-05-30 --config config\v4.yaml --output results\v4_artifacts --inputs-prod --borrow-feed <pb_borrow_feed.csv>
```

PB-gated dry-run command:

```powershell
python scripts\run_v4_pb_live_dry_run.py --asof 2026-05-30 --config config\v4.yaml --output results\v4_artifacts --borrow-feed <pb_borrow_feed.csv> --v3-cache-dir results\pillar5_artifacts
```

The gated wrapper writes `pb_borrow_validation.json` first. If validation fails, it exits 1 before invoking `run_v4_pipeline.py` and no weights cache is produced.

Launch evidence bundle command:

```powershell
python scripts\build_v4_launch_evidence_bundle.py --asof 2026-05-30 --config config\v4.yaml --output results\v4_launch_evidence --borrow-feed <pb_borrow_feed.csv> --v3-cache-dir results\pillar5_artifacts
```

The bundle command runs the PB-gated dry-run, evaluates
`scripts\check_v4_launch_go_no_go.py`, and writes
`v4_launch_evidence_bundle.json`.

For an externally delivered feed, use the strict source-attested wrapper:

```powershell
python scripts\run_real_pb_launch_evidence.py --asof <trading_date> --config config\v4.yaml --output results\real_pb_launch_evidence --borrow-feed data\raw\pb_borrow_current.parquet --ingestion-manifest results\real_pb_launch_evidence\pb_ingestion_manifest.json --v3-cache-dir results\pillar5_artifacts
```

It verifies the manifest hash and attestation, dates, ranges, timestamps,
freshness, active-short coverage, nonzero locates, and the PB-gated V4 dry run.
Only a `READY` result can update live readiness.

The repository currently has no real PB/vendor file. Therefore
`results/real_pb_launch_evidence/real_pb_launch_evidence.json` correctly
reports `BLOCKED`; fixtures cannot clear this external-data blocker.
