# Tasks: candidate-recovery-cli

## 1. Read-only recovery

- [x] 1.1 Expose bounded validated digest/bytes reconciliation.
      src/dreaming/public-candidate-postgres.ts.
      (Req: Evidence remains separate from interpretation)
- [x] 1.2 Add explicit operator list/read CLI and database regression.
      tools/agent/recover-public-candidates.mjs, qa/postgres/public-candidate-integration.mjs, test/public-candidate-postgres.test.mjs, test/qa-contract.test.mjs.
      (Req: Runtime, persistence, and authority remain separable)
