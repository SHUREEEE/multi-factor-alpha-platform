# V5 Completion And Real PB Handoff

## Status

- V5 portfolio-construction experiment: `COMPLETE`
- Selected V5 research candidate: `orthogonalized_week52_cost_aware`
- Real PB ingestion and strict launch-evidence workflow: `IMPLEMENTED`
- Real PB file delivery: `NOT DELIVERED`
- Live launch: `BLOCKED`

The implementation does not convert missing external PB data into a synthetic
success. Test fixtures prove the workflow, but only an explicitly attested PB
source file with a matching SHA256 manifest can produce strict `READY`
evidence.

## V5 Full-Sample Result

The experiment uses realized stock `return_1d` from 2014 to 2024 with T+1
weight alignment, linear transaction cost, square-root impact proxy, and a
historical borrow-cost proxy.

| Scenario | Net Sharpe | Net annual return | Max drawdown | Annual turnover | Implementation drag | Pass |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `baseline_keep_week52` | 0.0263 | -0.17% | -22.47% | 45.31x | 0.6735 | No |
| `keep_week52_cost_aware` | 0.2479 | 2.06% | -21.66% | 36.92x | 0.5572 | Yes |
| `drop_week52_cost_aware` | 0.2508 | 1.95% | -24.75% | 38.26x | 0.5799 | Yes |
| `half_week52_cost_aware` | 0.2779 | 2.32% | -24.31% | 37.69x | 0.5708 | Yes |
| `orthogonalized_week52_cost_aware` | 0.3245 | 2.77% | -20.81% | 38.48x | 0.5831 | Yes |
| `drop_week52_low_turnover_soft_neutral` | 0.2813 | 2.03% | -20.52% | 25.60x | 0.3909 | Yes |

The selected candidate has the highest net Sharpe among passing scenarios.
The low-turnover candidate is also important because it cuts annual turnover
and implementation drag much more aggressively.

These results are not directly comparable with the v4 acceptance Sharpe 1.05.
V5 uses realized stock returns and explicit costs, while the existing v4
acceptance artifact is a separate engineering/replay evidence path.

Primary artifacts:

- `results/v5_portfolio_experiments/v5_experiment_summary.csv`
- `results/v5_portfolio_experiments/v5_daily_results.parquet`
- `results/v5_portfolio_experiments/v5_selected_weights.parquet`
- `results/v5_portfolio_experiments/v5_experiment_manifest.json`
- `results/v5_portfolio_experiments/v5_experiment_report.md`

## Reproduce V5

```powershell
python scripts\run_v5_portfolio_experiments.py --config config\v5_portfolio_experiments.yaml --output results\v5_portfolio_experiments
```

The config contains the keep/drop/half-weight/orthogonalized
`week_52_high` variants plus the lower-turnover soft-neutralization scenario.

## Real PB Feed Workflow

### 1. Map Vendor Columns

Start from `config/pb_borrow_feed_mapping.example.yaml` and map the delivered
vendor columns to:

```text
date
symbol
locate_available_shares
borrow_rate_bps
utilization_pct
htb_flag
feed_timestamp_utc
```

### 2. Canonicalize And Attest The Real Source

```powershell
python scripts\ingest_pb_borrow_feed.py --source <vendor_pb_file> --mapping <mapping.yaml> --output data\raw\pb_borrow_current.parquet --manifest results\real_pb_launch_evidence\pb_ingestion_manifest.json --source-name <pb_name> --attest-real-pb-source
```

The manifest records source/canonical SHA256 hashes. Do not pass
`--attest-real-pb-source` for generated, test, or synthetic files.

### 3. Run Strict Launch Evidence

```powershell
python scripts\run_real_pb_launch_evidence.py --asof <trading_date> --config config\v4.yaml --output results\real_pb_launch_evidence --borrow-feed data\raw\pb_borrow_current.parquet --ingestion-manifest results\real_pb_launch_evidence\pb_ingestion_manifest.json --v3-cache-dir results\pillar5_artifacts
```

The strict workflow requires:

- explicit real-source attestation;
- canonical file SHA256 match;
- valid schema and units;
- non-negative locates and borrow rates;
- utilization in `[0, 1]`;
- no future business date or publication timestamp;
- required active-short coverage;
- freshness within the configured business-day SLA;
- nonzero required locates;
- successful PB-gated V4 production dry-run.

## Current PB Blocker

No real PB/vendor borrow file is present in this workspace. The current strict
evidence is therefore correctly:

```text
status: BLOCKED
failures:
  - PB_FEED_STRICT_VALIDATION_FAIL
  - PB_SOURCE_MANIFEST_INVALID
```

See `results/real_pb_launch_evidence/real_pb_launch_evidence.json`.

The blocker can only be cleared by delivering a real PB file and running the
commands above. Repository code cannot create that external evidence honestly.

## Verification

Focused V5 and V4/PB regression suite:

```text
31 passed
```

The suite covers V5 cost-aware construction, factor variants, experiment
artifacts, PB vendor mapping, source attestation, strict schema/range checks,
V4 PB validation, PB-gated dry-run, launch evidence, and turnover-aware
neutralization.
