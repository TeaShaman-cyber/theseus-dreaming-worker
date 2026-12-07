# Tasks: canonical-public-admission

## 1. Admission invariants

- [x] 1.1 Canonical evidence and packet identity with regression tests.
      tools/agent/prepare_history_public_packet.py, tools/agent/run-history-public-packet.mjs, test/history-public-admission.test.mjs, test_py/test_history_public_packet.py.
      (Req: No accepted evidence means no model work)
- [x] 1.2 Enforce deadline at physical dispatch.
      tools/agent/run-history-public-packet.mjs, test/history-public-admission.test.mjs.
      (Req: Failure and cost boundaries are explicit)
- [x] 1.3 Document and verify real historical readback.
      docs/history-public-selection.md.
      (Req: Every derived proposal is typed and provenance-bearing)
