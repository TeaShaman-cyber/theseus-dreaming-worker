# Native exact property retrieval (#190)

Offline control using the verified #204 native observation packet. The two
lookup keys are author-bound from the NIM matched diagnostic (PR #207):
R04 result.json member SHA256 and Birch v6 KNOWN_FAILURE event ordinal 4.
No answer is stored in the lookup implementation. The returned property
is read from the exact digest-bound source, with full scope, source digest,
member/ordinal and locator. Existing artifact and journal verifiers are
reused. The pure lookup accepts a trusted packet from preparePacket, not
an arbitrary caller-provided authority. Source paths are fixed.

Both omitted details recovered; wrong scope, role, revision, work identity,
property, ordinal, tampered, missing or ambiguous evidence yields UNKNOWN.
Compact packet JSON 5841 bytes (no newline), two supplemental receipts
1708 bytes (JSON array, no newline). This is an incremental evidence size,
not measured prompt tokens or execution cost. A manually selected key is
not a general natural-language binding solution. The model's earlier Q11
substitution is not accepted. No new model calls, no production changes.

Replay with Node 22:
`node research/runs/20261204-native-property-lookup/lookup.mjs`
The first two lines are the existing verification reports; remaining JSON
must reproduce report.json. The five new native tests and full JS suite
(586 tests) passed. This establishes exact lookup on two known properties,
not automatic query selection, general retrieval recall, or scientific truth.
