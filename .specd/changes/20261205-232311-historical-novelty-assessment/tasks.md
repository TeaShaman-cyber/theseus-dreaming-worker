# Tasks: historical-novelty-assessment

## 1. Receipt contract and exact baseline

- [ ] 1.1 Add strict facet-based historical novelty receipt and validation.
      src/dreaming/historical-novelty.ts.
      (Req: Historical novelty is scoped and separate from proposal authority)
- [ ] 1.2 Add normalized exact-claim matching that never infers novelty from a miss.
      src/dreaming/historical-novelty.ts, test/historical-novelty.test.mjs.
      (Req: Deterministic sufficiency precedes additional model work)
- [ ] 1.3 Document scope, privacy and the #218 calibration disposition.
      docs/historical-novelty.md, contracts/dreaming-worker.yaml.
      (Req: Historical novelty is scoped and separate from proposal authority)
