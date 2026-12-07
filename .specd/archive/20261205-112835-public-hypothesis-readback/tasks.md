# Tasks: public-hypothesis-readback

## 1. Operator readback

- [x] 1.1 Replace path-controlled CLI input with bounded stdin.
      tools/agent/run-history-public-packet.mjs, test/history-public-admission.test.mjs.
      (Req: Failure and cost boundaries are explicit)
- [x] 1.2 Read partial/complete hypotheses through existing validated journal.
      tools/agent/run-history-public-packet.mjs, test/history-public-admission.test.mjs.
      (Req: Disagreement is preserved)
- [x] 1.3 Verify real stored candidate and document operator readback.
      docs/history-public-selection.md.
      (Req: Every derived proposal is typed and provenance-bearing)
