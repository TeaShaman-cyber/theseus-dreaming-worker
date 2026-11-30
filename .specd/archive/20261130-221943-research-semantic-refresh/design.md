# Design: research-semantic-refresh

## Non-goals

No production cache, inference, change feed, or semantic truth guarantee.

## Affected areas

- research/evidence-preparation/semantic-refresh-fixtures.mjs: authored transitions and gold.
- research/evidence-preparation/semantic-refresh.mjs: exact request keys and coverage guard.
- research/evidence-preparation/test-semantic-refresh.mjs: independent controls.
- research/evidence-preparation/README.md: result and limitations.
- test/evidence-preparation-research.test.mjs: existing research test entrypoint.
- research/runs/20261201-semantic-refresh/: frozen result and manifest.

## Approach

Use existing prepare/admission. For independent synthetic obligations, project all
eligible sources per atom; require exact observed graph source roster against a
separate expected roster derived from the supplied source snapshot and reject
partial/stale coverage. The guard checks roster agreement only, not completeness
of the real corpus or extraction. Bind cached candidate to exact serialized local
request including context, subject/revision/time, semantic question, model,
prompt, extractor, query identity, and all eligible sources. Whole-snapshot arm
adds the full snapshot to the key. Negative control keys only old cited source
bytes and can miss additions. Full refresh never reuses. Scripted labels from
manual gold simulate fresh successful interpretation, not a model. Revalidate
safe reused candidates using existing admission. No candidate for blocked or
unassessed input. Measure interpretation requests, stale state/ref hits, blocked
cases and exact output parity against fresh arm. Include counterevidence, missing
edge, provenance-only change, irrelevant source, scope/time change, version
change and restored coverage. Exact time in key is conservative.

## Key decisions

Only a synthetic atom-local task, not equivalent to the old batched prompt.
No cache of real model results, no assumption of semantic correctness from
schema validity. Reuse scope limited to exact eligible packet and versions.

## Trade-offs

Full source preparation and independent roster checks cost work. No token or
latency claims. Scripted labels deliberately remove stochastic model error.

## Spec impact

No-op deltas; preserve evidence provenance and coverage.

## Testing

Red/green, independent manual labels, adversarial roster and version controls,
exact archive replay, existing research suite and native SpecD.
