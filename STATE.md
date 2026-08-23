# Project State

Last updated: 2026-08-24

This file is the project-level memory for current facts, decisions, blockers,
and next priorities. It is not a blanket release approval. Only the primary
coordinator updates it, serially, after material evidence or a decision.

## Governance

- `决策`: The repository adopts `docs/loop_engineering_governance.md` as its
  project-specific development and delivery baseline from 2026-08-16.
- `已验证事实`: `AGENTS.md` contains the mandatory execution summary.
- `已验证事实`: The adoption-time audit is recorded in
  `docs/governance_self_audit_2026-08-16.md`.
- `未知`: No independent Verifier has yet approved the governance adaptation.
- `已验证事实`: `README.md` now presents V6.5 as the current best research
  candidate, keeps V5 as a cost-aware diagnostic milestone, and exposes the
  project governance and claim-boundary entry points. This is a documentation
  update, not release approval.
- `决策`: On 2026-08-24 the product owner explicitly authorized the three
  TDX-derived universe CSV files listed in `docs/data_policy.md` for public
  distribution in this repository. This is not blanket vendor-data, research,
  investment, deployment, or live-trading approval.
- `已验证事实`: Public V5/V6 docs and research manifests use repository-relative
  paths or stable external-data labels instead of local machine paths.


## Current Product And Research State

| Workstream | State | Evidence and boundary |
| --- | --- | --- |
| v1 research platform | `passed` | Research pipeline and weak-result diagnosis are documented; this is not an investability claim. |
| V4 engineering candidate | `blocked` for live launch | `17 PASS / 0 PARTIAL / 0 FAIL` locally, while `results/v4_launch_go_no_go.json` remains `BLOCKED`. |
| V5 cost-aware experiment | `passed` as research task | `docs/v5_completion_handoff.md`; selected net Sharpe 0.3245 is not live-ready evidence. |
| V6.5 TDX US research candidate | `passed` as current research candidate | `docs/v6_tdx_us_research_summary.md`; full-sample net Sharpe 0.91, net annual return 9.68%, max drawdown -11.31%, and 7.50x annual turnover. 2026 YTD fixed-window return remains -0.45%, so this is not live-ready evidence. |
| Real PB launch evidence | `blocked` | Attested real PB file is absent; strict evidence reports `PB_FEED_STRICT_VALIDATION_FAIL` and `PB_SOURCE_MANIFEST_INVALID`. |
| Full-universe market-cap attribution | `blocked` | Full 516-name coverage contract is not met; only the documented 416-name subset has restored no-fallback attribution. |
| Loop governance adoption | `in_progress` | Rules and self-audit are implemented; independent semantic review remains open. |

## Non-Negotiable Decisions

- `决策`: Live launch remains blocked until real PB evidence passes and a
  release owner separately authorizes launch.
- `决策`: Do not convert V4 acceptance, V5 research results, synthetic inputs,
  subset attribution, or historical success into stronger claims.
- `决策`: Large or licensed artifacts follow `docs/data_policy.md`; durable
  small governance evidence is indexed under `evidence/`.
- `决策`: Existing uncommitted work belongs to its current owners. Future
  tasks inspect and preserve it unless their authorization envelope explicitly
  includes those files.

## Workspace Snapshot At Adoption

- `已验证事实`: 60 `test_*.py` modules and 324 test functions were discovered.
- `已验证事实`: GitHub CI installs `requirements.txt` and runs
  `python -m pytest` on pushes and pull requests.
- `已验证事实`: A full run with an isolated repository temp directory
  completed 322 passed, 2 failed, and 2 warnings. The two failures are
  pre-existing V4 documentation phrase assertions; this governance adoption
  did not change Python behavior.
- `已验证事实`: The worktree had 46 changed or untracked status entries. Ten
  tracked files accounted for 393 insertions and 93 deletions at the snapshot.
- `推断`: Because historical work has no common task ledger or file-ownership
  record, those 46 entries cannot be safely treated as one task or assigned a
  single completion state.

## Next Priorities

1. Obtain and attest a genuine PB/vendor borrow feed, then run the strict
   launch evidence workflow without synthetic substitution.
2. Add independent review ownership and branch/release protection outside the
   repository where supported.
3. Start task-level run logs and evidence indexes for the next material change;
   do not retroactively invent ownership for current uncommitted work.
4. Establish stage 08 loop metrics and owners: task budget use, loop count,
   gate pass rate, rollback rate, and lightweight-path escalation rate.
5. Add the missing full-universe fundamentals source before changing the
   attribution claim boundary.
