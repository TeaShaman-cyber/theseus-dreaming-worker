# Design: research-evidence-preparation

## Non-goals

No runtime or authority change, no claims that synthetic roles authenticate sources, no new model stage in production. Preserve original evidence and do not rewrite execution history.

## Affected areas

- `research/evidence-preparation/prepare.mjs`: typed synthetic preparation and unresolved residuals.
- `research/evidence-preparation/pilot.mjs`: bounded comparison and future clean-source guard.
- `research/evidence-preparation/fixtures.mjs`: fixed manually labeled cases.
- `research/evidence-preparation/source-custody.mjs`: reject dirty tracked or untracked execution inputs.
- `research/evidence-preparation/test-source-custody.mjs`: focused regression on an isolated fixture Git repository.
- `research/evidence-preparation/README.md`: record retrospective lifecycle and historical limitation.
- `test/evidence-preparation-research.test.mjs`: canonical regression entrypoint.

## Approach

For known typed records, validate subject, revision, role, timestamp, schema and vocabulary; preserve unknown or unresolved instead of unsupported truth. Only residual prose is batched. The experiment uses a single bounded free model to compare raw and prepared arms, not independent production reasoners. No further model call solely for formatting. Before future execution verify Git status and exact HEAD with a read-only clean-checkout guard. Outputs go outside checkout. Existing receipt digest pins and offline replay remain unchanged.

## Key decisions

No-op deltas maintain the core contract. Use repository-native lifecycle as a corrective review, not a claim it preceded the previous implementation. A clean snapshot is necessary for execution provenance but cannot authenticate fixture metadata or prevent concurrent modification.

## Trade-offs

Guard rejects unrelated dirty files rather than guessing import dependencies. Historical execution cannot be retroactively proved by a new guard. Experimental reduction is not approval for new runtime inference.

## Spec impact

Deterministic sufficiency precedes additional model work, model output remains untrusted, evidence stays separate from interpretation, and failure/cost boundaries stay explicit. No dependent spec changes.

## Testing

Existing preparation and replay tests, new dirty-checkout regression including staged/untracked cases, exact frozen receipt replays, native validation, canonical QA and exact-head review. No live model rerun needed for this corrective change.
