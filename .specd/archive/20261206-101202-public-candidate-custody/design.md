# Design: public-candidate-custody

## Approach

Store the original candidate string, not JSONB, keyed by its SHA-256. Validate using existing public admission validator without persisting its admitted result. Parameterized INSERT ON CONFLICT DO NOTHING; new client readback on both success and ambiguous insert. Read distinguishes missing from invalid/unavailable (error). No inference imports beyond reuse of the validation module; no automatic admission. Stage only through trusted discovery composition. Existing journal stays unchanged. Root exclusion and automated admission are explicitly later work.

## Affected areas

- `src/dreaming/public-candidate-postgres.ts`
- `infra/postgres/dw_public_candidates_v1.sql`
- `test/public-candidate-postgres.test.mjs`
- `docs/history-public-selection.md`

## Testing

Focused restart, exact duplicate, changed digest, corrupted data, unavailable readback and ambiguous insert tests. Existing QA. Live migration is separate.
