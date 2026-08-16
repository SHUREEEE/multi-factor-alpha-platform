# Loop Engineering V2.2 Project Governance

## Status And Scope

This document adapts the user-provided `260813循环工程V2.2-治理升级(1).html`
into an executable governance baseline for this repository. It applies from
2026-08-16 to research, code, data, documentation, validation, and delivery.
It does not authorize Git, PR, CI, merge, database, credential, deployment,
release, rollback, or production actions. Higher-priority user and platform
instructions still prevail.

The governing idea is simple: development is a stateful delivery loop with a
budget, evidence, explicit ownership, and human gates. It is not an unlimited
code-and-retry loop.

## Non-Negotiable Outcomes

1. Start from the business result and its acceptance boundary, not from an
   implementation guess.
2. Deliver the smallest complete, usable, and verifiable result first.
3. Carry evidence when moving forward or routing a failure backward.
4. Fail closed when data, attribution, authorization, or launch evidence is
   insufficient.
5. Keep research acceptance, repository integration, and live release as
   separate decisions.
6. Preserve existing work and make every change attributable to one task.

## Authorization Envelope

Before material execution, establish the following fields. They may be stated
in the request, inferred safely from repository context, or recorded in a task
log. A missing critical field changes the task to `blocked`.

| Field | Required meaning |
| --- | --- |
| Goal | Business or research outcome to create |
| Scope | Files, modules, data, and behavior allowed to change |
| Non-scope | Tempting adjacent work deliberately excluded |
| Objects | Exact repositories, files, environments, or datasets in scope |
| Acceptance | Observable conditions that mean the task is done |
| Evidence | Tests, commands, reports, metrics, or review needed |
| Risk | Data, research, compatibility, security, or operational risk |
| Prohibitions | Actions that must not be taken |
| Stop conditions | Failure, budget, approval, or retry threshold that ends work |

## Delivery Stages

| Stage | Question | Repository-specific exit evidence |
| --- | --- | --- |
| 01 Discover | Why, for whom, and what counts as done? | Goal, scope, non-scope, claim boundary, acceptance |
| 02 Product | How will a user or reviewer consume the result? | Workflow, output contract, reviewer entry point |
| 03 Architecture | How can the system carry it safely? | Data contract, ADR when material, PIT/security/licensing checks |
| 04 Orchestration | Who does what, in which order, within what budget? | Dependency order, owner, file ownership, test plan |
| 05 Maker | What is the smallest correct change? | Focused implementation and near-end self-test |
| 06 Verifier | What evidence could disprove acceptance? | Independent review or objective acceptance evidence |
| 07 Release | How can it enter the repository or a real environment safely? | Full regression, release evidence, rollback plan, explicit approval |
| 08 Operate | What happened after delivery and what should change next? | Metrics, incidents, feedback, recalibration, next requirement |

Lightweight tasks may compress stages 01 to 04 into a short authorization
envelope. No task may skip the risk gate merely because the implementation is
small.

## Task State Contract

Only these task states are valid:

| State | Entry condition | Allowed exit |
| --- | --- | --- |
| `ready` | Dependencies, acceptance, owner, and budget are present | `in_progress` |
| `in_progress` | Maker owns an isolated, recorded attempt | `blocked`, `failed`, `passed` |
| `blocked` | External dependency or human gate is missing | `in_progress` after evidence, or `failed` by owner |
| `failed` | Verification rejected, budget ended, or scope was violated | Terminal for this attempt |
| `passed` | Acceptance evidence is complete and independently approved where required | Terminal for this attempt; integration only |

A failed attempt returns to stage 04 for re-splitting before a new `ready`
attempt is created. A passed task does not grant release authority.

## Evidence Contract

Every material conclusion must use one of these labels:

- `已验证事实`: directly supported by a current file, command, test, report,
  metric, or external evidence anchor.
- `推断`: a reasoned conclusion from facts, with assumptions stated.
- `未知`: not established by available evidence.
- `决策`: an authorized choice and its owner, not proof that the choice worked.

Evidence should identify the command or artifact, observation, timestamp or
version when relevant, and the acceptance criterion it supports. User consent
is authority, not evidence. Historical success and synthetic fixtures do not
replace current real-world acceptance.

Small durable evidence belongs under `evidence/<release-or-task-id>/`. Large or
licensed artifacts follow `docs/data_policy.md`. The default retention target
is 365 days unless stage 01 records another policy.

## Failure Routing And Retry Budget

| Failure | Route |
| --- | --- |
| Goal, value, scope, or acceptance unclear | Stage 01 |
| Workflow or architecture invalid | Stage 02 or 03 |
| Focused test or verifier rejection | Stage 05, smallest causal repair |
| Dependency missing | `blocked`, record dependency owner and review date |
| Budget exhausted | Freeze evidence; Tech Lead decides task budget, product owner decides project budget |
| Human gate rejected | Owning stage, with rejection reason; never resubmit unchanged |
| Integration conflict | Stage 05 for local cause, stage 04 for structural cause |
| Production anomaly | Rollback only with authorization, then stage 08 creates a new stage 01 requirement |

Within an authorized task, the same root cause may be repaired at most three
times. Renaming or splitting the symptom does not reset the count. A formal
`failed` state ends that attempt immediately; consecutive failed attempts must
be re-planned rather than retried blindly.

## Roles And Gates

| Role | Responsibility |
| --- | --- |
| Product owner | Business goal, scope, project budget, final business acceptance |
| Tech Lead or maintainer | Architecture, task budget, dependency and integration order |
| Maker | Minimal implementation and self-test; cannot self-approve |
| Verifier | Attempts to disprove acceptance in an isolated review context |
| Release owner | Explicit repository integration or environment release decision |

For this personal repository, one person may wear several human roles, but the
decision records must remain separate. Automated tests may objectively verify
behavior; they do not approve research claims, risk acceptance, or production
release.

These always require separate authorization: commit, push, PR or CI mutation,
merge, database access or mutation, credentials, real environments,
deployment, release, rollback, and production operations.

## Integration And Closeout Gates

Task acceptance is not release acceptance. Integration follows declared
dependency and ownership order. After integration, run the appropriate full
regression, contract, and end-to-end checks. Freeze the release candidate after
it passes; any later edit reopens verification.

After the final edit, only these classes of action remain:

1. `VERIFY`: run the promised checks and record results.
2. `SEAL`: update evidence, task state, claim boundary, and next step.
3. `CLEANUP`: close preview services and command sessions owned by the task.
4. `FINAL`: report conclusion, completed work, remaining risk, decisions
   needed, and next step.

Long-running reviews report verifiable progress at least every 120 seconds.
Ten continuous minutes without new evidence is a stalled review, not a reason
for blind retry. Waiting for approval is reported immediately and ends the
current attempt.

## Project-Specific Claim Gates

- A passing unit or acceptance suite does not prove alpha, investability, or
  live readiness.
- V4 engineering acceptance and V5 realized-return experiments are different
  evidence paths and must not be compared as if they were identical studies.
- Full-universe Barra-style attribution remains fail-closed without the market
  cap coverage contract; subset evidence must be labeled as subset evidence.
- Synthetic or test PB feeds cannot clear the real PB launch gate.
- The authoritative current decision remains `LIVE LAUNCH = BLOCKED` until an
  attested real PB feed passes the strict evidence workflow and a release owner
  separately approves launch.

## Operational Records

- `AGENTS.md`: mandatory agent behavior.
- `STATE.md`: current project facts, decisions, blockers, and next priorities;
  updated serially by the primary coordinator.
- `evidence/`: durable small evidence indexes and release/task bundles.
- Pull request and review templates: authorization, validation, independent
  review, claim boundary, and separate-release gates.
- `docs/governance_self_audit_2026-08-16.md`: adoption-time gap assessment.
