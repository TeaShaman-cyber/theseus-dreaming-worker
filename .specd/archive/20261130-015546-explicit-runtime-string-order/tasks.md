# Tasks: explicit-runtime-string-order

## 1. Preserve identity

- [x] 1.1 Witness previous UTF-16 identity and ID ordering.
      test/runtime-string-order.test.mjs — legacy fingerprint comparison.
      (Req: Deterministic sufficiency precedes additional model work)
- [x] 1.2 Apply explicit comparator without changing canonical wire bytes.
      src/dreaming/source-batch-receipt.ts — same canonical digest.
      (Req: Exact source batch acknowledgement candidate)
- [x] 1.3 Run focused tests and validate native no-op archive.
      test/runtime-string-order.test.mjs — deterministic witnesses.
      (Req: Recovery handoff candidate validation)
