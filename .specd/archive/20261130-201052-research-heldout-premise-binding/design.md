# Design: research-heldout-premise-binding

## Non-goals

No new production inference stage, source authentication, authority promotion, graph database, or runtime dependency.

## Affected areas

- research/evidence-preparation/heldout-fixtures.mjs: independently specified synthetic source text and gold.
- research/evidence-preparation/heldout.mjs: deterministic planning, bounded requests, strict admission and replay.
- research/evidence-preparation/run-heldout.mjs: explicit one-route research invocation and receipt.
- research/evidence-preparation/run-heldout-cpu.mjs: hosted-only loopback transport with fixed pins and token preflight.
- research/evidence-preparation/test-heldout-archive.mjs: independently pinned offline aggregate regression.
- research/runs/20261130-heldout-premise-phi4/: original hosted run payloads and limitations.
- research/evidence-preparation/test-heldout.mjs: focused controls for semantic cases, abstention and receipts.
- .github/workflows/heldout-premise-cpu.yml: explicitly selected hosted CPU experiment using verified pinned weights and binary.
- research/evidence-preparation/heldout-observations/: separate original receipts for each route.
- research/evidence-preparation/README.md: experimental provenance and limitations.
- test/evidence-preparation-research.test.mjs: canonical offline entrypoint.

## Approach

Reuse prepare, verdict, validatePremises, strict JSON parser and source custody. Raw receives all sources and atoms, hybrid receives only unresolved atoms and their eligible sources. Structured control needs zero hybrid calls. Preserve complete state/ref accuracy, partial coverage, unknown vs unassessed, and unsupported ALLOW. Freeze manual gold before invocation. Stop at first transport/accounting failure in each separate trial. Catalog-zero is not independent billing confirmation. Solar first HTTP400, no quality result; separate CPU trial uses Model Usage Lab pinned Phi4 Q4_K_M and llama.cpp b12849, hosted runner only, fixed loopback, 11 sequential calls, 180s deadline, 20min job, no persistent weights or external inference API. Preserve API wire identity and use distinct local accounting.

## Key decisions

Separate this experiment from PR #156. Use exact source and fixture hashes; never use gold in requests. No post-hoc repair.

## Trade-offs

Six authored cases, correlated paraphrases and narrow metadata vocabulary. A successful response is not proof of truth or generalization. A missing or malformed response must not be scored as an observed model decision.

## Spec impact

No-op deltas; preserve deterministic sufficiency, untrusted model output, provenance and bounded failures.

## Testing

Red/green focused tests, existing archive wrappers, native lifecycle and canonical QA. Inspect and retain exact observation bytes.
