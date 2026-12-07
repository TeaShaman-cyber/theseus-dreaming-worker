# Design: stored-public-baseline

## Approach

Separate trusted selection and execution invocations. Read exact candidate by digest through the existing validated PostgreSQL store; missing candidate returns NOT_FOUND without reading provider eligibility. Corrupt/unavailable custody throws. Delegate recovered bytes and explicit digest to the existing public admission validator and readback-first executor. Default without route is readback-only. Trusted runtime caller remains responsible for operator admission and provider eligibility; digest is not a credential. Reuse the existing PostgreSQL integration lane to exercise two-invocation custody, one synthetic callback, exact replay, updated selection and missing digest.

## Affected areas

- `src/dreaming/public-candidate-postgres.ts`
- `qa/postgres/public-source-version-integration.mjs`
- `test/public-candidate-postgres.test.mjs`
- `tools/ci/heavy-postgres`
- `test/qa-contract.test.mjs`
- `docs/history-public-selection.md`

## Testing

Focused missing/corrupt readback and real PostgreSQL composition in existing hosted lane. Existing QA, no external model invocation.
