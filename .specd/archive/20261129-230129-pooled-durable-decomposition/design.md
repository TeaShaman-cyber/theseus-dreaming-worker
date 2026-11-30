# Design: pooled-durable-decomposition

## Non-goals

No new retries, inference, source admission, persistence, scheduler or authority. No changes to selector or journal schema. No metric-driven rule suppression.

## Affected areas

- `src/dreaming/pooled-durable-pilot2.ts` — extract cohesive private helpers.
- `test/pooled-durable-pilot2.test.mjs` — retain observable journal and callback boundaries.

## Approach

Separate verified completion classification and cooldown key projection from orchestration. Execute one admitted perspective in a private async helper with the same failure boundary, callback counter and clock. Keep START insertion/readback, rotation update and outcome append in the outer loop. Preserve preflight throws and storage-unknown catch. No additional async boundary before START or between callback counting and infer; the helper return introduces an await before outcome append. Preserve exact result construction and journal data.

## Key decisions

Use small pure helpers for synchronous classification; one async helper for existing model execution. Counter increment remains immediately before adapter invocation. No-op native delta; spec text unchanged.

## Trade-offs

More local functions but fewer interleaved responsibilities. No new state object, inheritance or policy abstraction.

## Testing

Baseline 21 focused tests; add event-order witness for START/readback/infer/outcome/completion and failure clock boundary. Run focused tests, typecheck, native diff gate, hosted QA, heavy PostgreSQL, mutations, Codex, Sonar and CRAP.

## Spec impact

Explicit resumable pooled execution and existing completion custody unchanged.
