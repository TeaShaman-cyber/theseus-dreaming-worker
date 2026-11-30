# Design: pooled-source-batch-decomposition

## Non-goals

No fixed-pair changes, policy changes, new async boundaries, retry or deployment. No rule suppression or coverage exclusions.

## Affected areas

- `src/dreaming/source-batch-run.ts` — private summary validation and disposition helpers for pooled traversal.
- `test/source-batch-run.test.mjs` — exact summary retention and rejection-order witnesses.

## Approach

Move the synchronous validation of identity, observed pass count, rotation and wake deadline into one predicate. Preserve the existing defensive budget bound and its documented equivalent-mutant annotation. After a valid summary has been recorded, classify completion custody and known pending decisions. Return a stop status or null to continue. Keep all awaits and the existing final pending precedence unchanged.

## Key decisions

Separate summary validation from completion validation because the original returns different observable work summaries for failures at these boundaries. Do not collapse them into a single predicate. Retain the fixed-pair code unchanged.

## Trade-offs

Two small helpers reduce nested conditions in the orchestration without introducing a new state machine or object.

## Testing

Run 22 existing tests and add exact summary retention witnesses before and after extraction. Typecheck, lint, native SpecD diff gate and hosted QA, mutations, Codex, Sonar and CRAP.

## Spec impact

Bounded pooled source batch and pooled batch orchestration preserves source boundary remain unchanged.
