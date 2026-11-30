# Transitive candidate refresh (#97)

Research only, Python 3.12. Sixteen disjoint six-node groups (96 candidate
nodes), 16 successive authored snapshots; additional 64 seeded edits in
the tests. No model, real history, production cache, or authority change.

Each leaf has a synthetic typed F/U/T value with optional source text
suffix; a nonleaf is an explicit three-valued conjunction. Every candidate
binds scope, node/version, source bytes or ordered parent artifact identities
and values. A hash of the result records the exact input identity and
provenance. This is a conditional dependency model, not semantic extraction,
natural-language interpretation, or proof of source truth.

The graph roster is checked against independently supplied node definitions.
Matching the roster does not establish real corpus completeness. Missing
edges or noncurrent coverage block the snapshot. Missing source/dependency,
cycle and downstream consumers remain unassessed (not an assessed U);
independent branches continue. No cached node can seed a cycle. The scope
is a single supplied snapshot identity, not an external provenance proof.

Three arms share the same evaluation semantics:
- full: no reuse;
- exact: reuse only matching complete request identity;
- value: negative control, replaces parent artifact IDs with values in
  the key, allowing obsolete provenance to survive unchanged conclusions.

The previous candidate map is process-local derived state from that arm's
immediately preceding execution, not authenticated storage or externally
supplied authority. Self-consistency hashes detect accidental corruption
but do not authenticate a forged cache. The independent recursive oracle
has no incremental cache and separately constructs candidate identities
and evaluates the three-valued rules. Compare all candidate records and
unassessed nodes, not just value labels.

| Arm | Computations | Hits | Artifact mismatches | Value mismatches | Blocked snapshots |
|---|---:|---:|---:|---:|---:|
| Full | 1339 | 0 | 0 | 0 | 2 |
| Exact | 400 | 939 | 0 | 0 | 2 |
| Value-only | 396 | 943 | 4 | 0 | 2 |

Exact reuse avoids 70.13% of synthetic computations in this control.
Two same-value changes (source bytes and interpretation version) each
require three exact computations; the value-only arm recomputes only
the leaf and retains two obsolete descendants. A cycle blocks two nodes;
a missing source blocks three. A missing edge or stale coverage blocks
all 96 and clears the prior candidate map; recovery rebuilds all 96.
Rewiring a dependency requires two computations, scope change all 96.
The four artifact mismatches count node/snapshot occurrences, not
independent model failures.

The counts are not measured model calls, token savings, latency, or
evidence of natural-language semantic accuracy. Exact provenance may
cause additional downstream refresh even when the value is unchanged.
We do not attempt fixed-point reasoning for arbitrary cycles; preserve
them as unresolved instead. Independent first-pass model analyses remain
independent under the existing worker contract.

Reproduce from repository root:
python3 -B research/evidence-workspace/dependent_probe.py
and compare result.json; test discovery includes exact replay.
