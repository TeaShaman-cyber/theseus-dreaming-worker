# Design: historical-novelty-assessment

## Approach

Implement a pure-core receipt schema and deterministic exact-claim baseline. Do not wire it into inference, storage, source acquisition, scheduling, or provider adapters.

The receipt is facet-based because a single hypothesis can contain an already-known empirical claim and a separately novel-looking relation. Each facet binds to the existing proposal fingerprint and work fingerprint. A facet records disposition, basis, rationale, limitations, and exact matched evidence references/hashes.

Source scopes are explicit and separate:
- PUBLIC_PROJECT: bounded public GitHub evidence.
- SESSION_SEARCH: operator-selected accepted-history projection.

Each scope preserves request/query fingerprint, requested/effective mode, retrieval status, coverage/currentness, queried/unavailable shards, and the exact inspected source references and evidence hashes. Raw evidence bodies and query text are not copied into the receipt. Session Search references force PRIVATE_ONLY visibility. Public-safe receipts may contain only public project evidence.

The deterministic baseline normalizes Unicode to NFKC, lowercases, collapses punctuation/whitespace to token separators, and fingerprints the result. It reports only exact normalized matches or NO_EXACT_MATCH. It never maps a miss to semantic novelty.

The receipt validator enforces:
- exact candidate and proposal fingerprints;
- every match belongs to an inspected source in the same source class and has the same evidence hash;
- ALREADY_DOCUMENTED has SAME_CLAIM or SAME_RELATION evidence;
- KNOWN_COMPONENTS_NEW_RELATION is operator-reviewed and has at least two distinct SAME_COMPONENT references;
- NO_MATCH_IN_COVERED_SCOPE is operator-reviewed, has no match evidence, and all relevant scopes have usable explicit coverage with no unavailable shards;
- partial/blocked retrieval or unknown coverage cannot support a no-match/new-relation claim;
- Session Search evidence cannot be labelled PUBLIC_SAFE;
- scientific novelty, factual validity, and usefulness remain NOT_ASSESSED.

Canonical sorting and a content fingerprint make the report reproducible. The report is not persisted by this module and does not authorize external egress.

## Affected areas

- src/dreaming/historical-novelty.ts
- test/historical-novelty.test.mjs
- docs/historical-novelty.md
- contracts/dreaming-worker.yaml

## Testing

RED/GREEN tests for Unicode normalization, exact duplicates, misses without novelty claims, per-facet dispositions, exact provenance/hash binding, visibility, partial/blocked/unavailable/unknown coverage, and fingerprint determinism. Run focused tests, full JS suite, typecheck, lint, SpecD and repo QA. No live Session Search or external model call in this implementation.
