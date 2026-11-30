# Tasks: research-heldout-premise-binding

## 1. Research witness

- [x] 1.1 Freeze new semantic cases, gold and deterministic baseline.
      research/evidence-preparation/heldout-fixtures.mjs — test identity, attribution, conflict and missing evidence.
      (Req: Deterministic sufficiency precedes additional model work)
- [x] 1.2 Implement bounded comparison and independent offline receipt replay.
      research/evidence-preparation/heldout.mjs, research/evidence-preparation/run-heldout.mjs, research/evidence-preparation/test-heldout.mjs, .github/workflows/heldout-premise-cpu.yml — reject unsupported refs, malformed output, missing accounting and partial claims.
      (Req: Model output is untrusted data)
- [x] 1.3 Record execution or blocker and validate native lifecycle.
      research/evidence-preparation/README.md, research/evidence-preparation/test-heldout-archive.mjs, research/runs/20261130-heldout-premise-phi4/, test/evidence-preparation-research.test.mjs — run existing and new offline witnesses, preserve exact receipt.
      (Req: Failure and cost boundaries are explicit)
