# Public packet-local handles — comparative pilot

Reused the existing packet-handles research context, with explicit opt-in
for this frozen PUBLICATION_SAFE input. The prior synthetic wire fingerprint
and observations remain unchanged. No production adapter or ledger change.

One call per route, 8192 output cap, zero-priced catalog routes only, same
public evidence and semantic task as public-intake v2. The compact schema,
messages and handle-escape guard differ; these are single historical paired
samples, not a controlled statistical estimate. The 429 request has no
reported usage. Both completed responses report zero cost.

| Route | Baseline input/output | Compact input/output | Disposition |
|---|---:|---:|---|
| ERNIE | 2052 / 4809 | unavailable | HTTP 429 |
| Solar | 2334 / 3564 | 1702 / 1130 | invalid schema |
| HY4 | 2155 / 7944 | 1658 / 7635 | validated |

HY4's four proposals contain 12 exact source references, restored without
inference: minified compact 4436 bytes versus expanded 6871 bytes. Manual
review: the answer distinguishes documented portability from empirical
performance, preserves unknown currentness, and proposes comparable tests.
This is not independent semantic review. A correct handle does not prove
that its source supports the claim. Solar omitted two required source_refs,
used local handles in claims and produced an invalid type spelling; it was
not repaired or admitted. Its lower token use is not a quality win.

Replay without inference:
node research/public-intake/handles/verify.mjs research/public-intake/handles/run-01

No ledger writes or production rollout. Next: bounded wire-format refinement
only if justified by these failures; no new serializer LLM. Reuse canonical
strict parsing and evaluate stable source references before promotion.
