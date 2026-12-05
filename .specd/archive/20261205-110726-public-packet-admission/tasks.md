# Tasks: public-packet-admission

## 1. Operator admission

- [x] 1.1 Separate preparation from admission and use anonymous public reads.
      tools/agent/prepare_history_public_packet.py, test_py/test_history_public_packet.py.
      (Req: No accepted evidence means no model work)
- [x] 1.2 Compose exact candidate admission with existing durable pool and bounded free-route checks.
      tools/agent/run-history-public-packet.mjs, test/history-public-admission.test.mjs.
      (Req: No accepted evidence means no model work)
- [x] 1.3 Document and verify actual prepared candidate and replay behavior.
      docs/history-public-selection.md.
      (Req: Failure and cost boundaries are explicit)
