# Tasks: pooled-source-batch-decomposition

## 1. Preserve behavior

- [x] 1.1 Witness summary retention at invalid metadata and completion boundaries.
      test/source-batch-run.test.mjs — exact result summary and stopping conditions.
      (Req: Bounded pooled source batch)
- [x] 1.2 Extract synchronous private validation and classification.
      src/dreaming/source-batch-run.ts — preserve budget, rotation, ordering and source acknowledgement.
      (Req: Pooled batch orchestration preserves source boundary)
- [x] 1.3 Verify focused tests, types, lint and native artifacts; hosted acceptance separate.
      test/source-batch-run.test.mjs — focused behavior witnesses.
      (Req: Bounded pooled source batch)
