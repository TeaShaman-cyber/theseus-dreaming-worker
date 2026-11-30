# Design: verified-session-work-design-path-correction

## Non-goals

No new intake, source permissions, authentication, provider routing, inference, persistence, checkpoint or production changes. No altered validation semantics or metric-driven rule suppression.

## Affected areas

- `src/dreaming/verified-session-work.ts` — separate page identity, segment identity and text bounds, cursor and final-page checks from orchestration.
- `test/verified-session-work.test.mjs` — preserve error precedence and existing exact output, failure and Unicode witnesses.

## Approach

Use types inferred from the existing schemas. Move contiguous checks into small private functions with exact condition and evaluation order retained. The outer loop reconstructs text in order, emits evidence only after full digest check, tracks message progression and calls a continuation validator. Cursor uniqueness and final completion remain mandatory. Keep output construction unchanged. Avoid a new abstraction for each boolean check; combine the cohesive validation checks.

## Key decisions

No-op spec deltas because this is behavior-preserving. Keep the synthetic-only and partial/unknown coverage constraints. Do not expose validators publicly. No new data retrieval. Compare old and new output or exact first error on a deterministic fixture mutation set during local QA; retain meaningful precedence tests in repository.

## Trade-offs

Smaller cohesive helpers reduce the amount of state to reason about in each operation. More function calls are negligible for bounded pages. The existing stateful sequence remains readable without a new state machine.

## Spec impact

Verified selected session evidence is unchanged. Exact evidence hashes, stable work identity, separate source lineage and failure boundaries are preserved.

## Testing

Baseline 20 focused tests. Add mixed-invalid precedence witnesses; run focused tests and canonical QA, mutation and exact-head review. Compare measured Sonar and CRAP on new head. CI results not inferred from local tests.

Corrective archive: prior local archive used a colon after the backtick path, which the committed diff gate does not accept. No source or requirement change since the witnessed comparison.
