# Design: candidate-recovery-cli

## Approach

Use the existing public-candidate adapter. Its bounded list verifies every digest and candidate before returning; a separate exact-digest read returns bytes. The operator CLI emits a compact digest index by default and exact bytes only when one digest is explicitly supplied. It performs no writes, provider lookup, admission or inference. Reuse the existing database QA lane to verify the list against real PostgreSQL, and unit tests cover failed readback recovery, corruption and bound overflow.

## Affected areas

- `src/dreaming/public-candidate-postgres.ts`
- `tools/agent/recover-public-candidates.mjs`
- `qa/postgres/public-candidate-integration.mjs`
- `test/public-candidate-postgres.test.mjs`
- `test/qa-contract.test.mjs`
- `docs/history-public-selection.md`

## Testing

Existing focused and full JS suite, TypeScript/lint, and hosted heavy PostgreSQL lane. SpecD native diff coverage must include the operator entry point.
