# Tasks: research-evidence-preparation

## 1. Corrective review

- [x] 1.1 Verify existing deterministic baseline, residual semantic work and frozen results.
      research/evidence-preparation/README.md — preserve historical limitations and verify all eight receipts.
      (Req: Deterministic sufficiency precedes additional model work)
- [x] 1.2 Reject dirty source before future model invocation.
      research/evidence-preparation/source-custody.mjs, research/evidence-preparation/pilot.mjs, research/evidence-preparation/test-source-custody.mjs — test dirty/staged/untracked and clean cases.
      (Req: Failure and cost boundaries are explicit)
- [x] 1.3 Validate native lifecycle and canonical regression entrypoint.
      test/evidence-preparation-research.test.mjs — run all local witnesses, then hosted exact-head review and QA.
      (Req: Model output is untrusted data)
