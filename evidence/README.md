# Evidence Archive

This directory stores small, durable evidence indexes for material tasks and
release candidates. Large, generated, licensed, or binary artifacts must
follow `docs/data_policy.md` and should be referenced by path, hash, or manifest
rather than copied here.

Use one directory per task or release:

```text
evidence/<release-or-task-id>/
  index.md
  manifest.json          # optional machine-readable evidence
  decision.md            # optional human gate decision
```

Each `index.md` should record:

- goal, scope, non-scope, owner, and task state;
- acceptance criteria and risk boundary;
- evidence classification: verified fact, inference, unknown, or decision;
- commands and artifacts with their observed result;
- Maker and Verifier identities or the explicit lack of independent review;
- repair count and failure routing;
- separate integration, release, or production authorization when applicable;
- final decision, remaining risk, and next step.

The default retention target is 365 days. A different policy must be recorded
in the stage 01 authorization envelope and checked again at release.
