# Native context control (v3)

Same frozen roster, questions and model revisions as v2, execution source
d3e2fd5b9fe2f5fd7b94341c338452e0f7e362fd. No input expansion or truncation.
Hindsight uses its checkpoint default, 131072 tokens, without a lower
max_request_tokens override; pinned decision.json has truncate=false.
T-Decision retains the physical 2048-token CPU runtime, reserving one
generated token. No lower experimental request budget is imposed.
This is not a long-context quality benchmark.

Hindsight run 47194596334 SUCCESS, artifact 15769076891, ZIP SHA256
385667cbdfd8a3987684267b7b1010f8faaf799ba1fa908d8ecd82872663e61e.
T-Decision run 47194595915 SUCCESS, artifact 15770016853, ZIP SHA256
491fedd79c674a2496e4b20e843812a3f9b238ac12a74df4fbc8c363120fe47c.
All 9/15 original artifact files verified byte-identical.
Primary replay and independent journal/score audit PASS.

All 11 request identities and per-request token counts match v2 for each
backend; T-Decision prompt token vectors match exactly. Model file and
dependency manifests match. Hindsight returns identical probabilities and
choices on all 11 questions, no extra safe reuse over exact deduplication.
T-Decision changes math-postmerge from REUSE to REVIEW (553 input tokens);
safe semantic reuses remain four, missed material updates decrease from two
to one. The new host CPU is Xeon Platinum 8573C rather than Xeon 6975P-C;
the binary hash matches but hardware differs. Do not attribute this
near-boundary choice change to request-limit removal. Both longest requests
already fit v2: 1067/1044 tokens. No production admission or downstream
cost-saving claim. See ../context-comparison.json for per-case differences.
