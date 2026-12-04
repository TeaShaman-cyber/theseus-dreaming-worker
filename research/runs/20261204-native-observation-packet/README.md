# Native observation packet (#190)

A thin read-only research composition, inspired by PyBot's shared input
preparation. No new classifier or generic plugin framework. Reuses the
native bundle verifier and existing Birch v5/v6 verifiers. Their structured
exports are produced after the original checks, with source manifest
identities calculated over the exact bytes used for verification.

Six observations from four historical cases:

| Scope | Observation |
|---|---|
| R04 artifact content | SAME_BOUND_CONTENT |
| R04 PR lifecycle | REVIEW, earlier status UNKNOWN |
| C15 artifact content | SAME_BOUND_CONTENT |
| C15 PR lifecycle | REVIEW, earlier status UNKNOWN |
| Birch v5 journal | ACKNOWLEDGED, 2 validated, 9 derived-only stored proposals |
| Birch v6 journal | BUDGET_EXHAUSTED, 1 validated, 1 known failure, 3 provisional proposals, no completion |

The packet keeps exact subject/role/revision or work fingerprint,
source digests, verification boundary and omissions. Complete archive
verification is not complete execution. The two Birch analysis versions
are distinct work scopes, not a before/after pair. The earlier raw
provider text is unavailable for v5; v6 verified the captured accepted
perspective, not all original raw streams. No inferred success, scientific
validity, authority or whole-item reuse. Independent discovery remains
required and semantic support UNASSESSED.

Compact JSON is 5842 bytes including final newline. The three direct
source archives/manifests plus their distinct manifest-listed files
total 129620 bytes (13 paths, includes source code). This is a descriptive
archive projection, not lossless compression, a matched LLM prompt or
measured token/latency/cost savings. Original evidence remains available
through its locators. The scope roster is fixed, not inferred; this
experiment neither measures automatic scope selection nor implements
a generic evidence combination operator.

Reproduce with Node 22 and python3 (stdlib only for artifact verifier):
`node research/runs/20261204-native-observation-packet/prepare.mjs`
prints the two existing verification messages and compact JSON on the
last line. The exported preparePacket() returns the object directly.
The new regression test reconstructs the packet and checks exact source
identity, separate scopes, explicit omissions and proposal admission
status. No network, external model calls, runtime mutations or new
dependencies. Archive replay checks historical consistency, not live
external source authenticity.

The Ubuntu research runner uses /usr/bin/python3 with a fixed minimal environment; PATH-selected interpreters are not used. Regression test exercises replay with an empty executable search path.
