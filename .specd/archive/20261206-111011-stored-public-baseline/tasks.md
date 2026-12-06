# Tasks: stored-public-baseline

## 1. Stored public baseline

- [x] 1.1 Compose explicit candidate digest recovery and baseline readback.
      src/dreaming/public-candidate-postgres.ts, test/public-candidate-postgres.test.mjs.
      (Req: No accepted evidence means no model work)
- [x] 1.2 Extend existing PostgreSQL QA and document invocation boundary.
      qa/postgres/public-source-version-integration.mjs, tools/ci/heavy-postgres, test/qa-contract.test.mjs, docs/history-public-selection.md.
      (Req: Runtime, persistence, and authority remain separable)
