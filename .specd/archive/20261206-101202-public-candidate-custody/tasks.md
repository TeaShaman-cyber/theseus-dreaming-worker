# Tasks: public-candidate-custody

## 1. Persist exact public candidates

- [x] 1.1 Stage and read exact unaccepted candidates with independent readback.
      src/dreaming/public-candidate-postgres.ts, infra/postgres/dw_public_candidates_v1.sql, test/public-candidate-postgres.test.mjs.
      (Req: Unaccepted public candidate custody)
- [x] 1.2 Document explicit admission and non-deployment boundary.
      docs/history-public-selection.md.
      (Req: Runtime, persistence, and authority remain separable)
