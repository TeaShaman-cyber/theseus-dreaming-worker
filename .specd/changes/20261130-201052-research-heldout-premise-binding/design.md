# Design: research-heldout-premise-binding

## Non-goals

No new production inference stage, source authentication, authority promotion, graph database, or runtime dependency.

## Affected areas

- research/evidence-preparation/heldout-fixtures.mjs: independently specified synthetic source text and gold.
- research/evidence-preparation/heldout.mjs: deterministic planning, bounded requests, strict admission and replay.
- research/evidence-preparation/run-heldout.mjs: explicit one-route research invocation and receipt.
- research/evidence-preparation/test-heldout.mjs: focused controls for semantic cases, abstention and receipts.
- research/evidence-preparation/README.md: experimental provenance and limitations.
- test/evidence-preparation-research.test.mjs: canonical offline entrypoint.

## Approach

Reuse prepare, verdict, validatePremises, strict JSON parser and source custody. Raw receives all sources and atoms, hybrid receives only unresolved atoms and their eligible sources. Structured control needs zero hybrid calls. Preserve complete state/ref accuracy, partial coverage, unknown vs unassessed, and unsupported ALLOW. Freeze manual gold before invocation. Stop at first transport/accounting failure. Catalog-zero is not independent billing confirmation.

## Key decisions

Separate this experiment from PR #156. Use exact source and fixture hashes; never use gold in requests. No post-hoc repair.

## Trade-offs

Six authored cases, correlated paraphrases and narrow metadata vocabulary. A successful response is not proof of truth or generalization. A missing or malformed response must not be scored as an observed model decision.

## Spec impact

No-op deltas; preserve deterministic sufficiency, untrusted model output, provenance and bounded failures.

## Testing

Red/green focused tests, existing archive wrappers, native lifecycle and canonical QA. Inspect and retain exact observation bytes.
