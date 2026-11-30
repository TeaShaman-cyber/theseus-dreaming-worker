# Minimum sufficient decision certificates (#97)

Research only: four frozen authored three-valued DNF policies, six snapshots.
No production inference or change in evidence authority. Source gold and source
text files are independently pinned; the experiment does not validate the
natural-language translation of these policies.

A certificate is a subset of known premise states for which every completion
of unassessed premises yields the same decision. U (assessed but unknown)
is distinct from an unassessed state. Inclusion-minimal means removing any
member loses sufficiency. Minimum cardinality is the smallest of those sets;
it is not necessarily the cheapest to retrieve or smallest in bytes.

DuckDB 1.4.3 groups exact full and partial valuations by possible decisions.
An independent Python completion oracle checks all 832 partial valuations;
an independent analytical construction (true terms, hitting sets of false
atoms, or a nonfalse term plus a nontrue hitting set for DEFER) matches all
361 minimal certificates across all 270 distinct full valuations.
80 valuations have multiple minimal certificates; 21 have different
certificate sizes. The minimum sizes are 1:108, 2:101, 3:48, 4:13.
These are exhaustive finite logical controls, not independent samples
of model or real-world performance.

| Snapshot | Decision | Minimum certificate | Certificate / full refs |
|---|---|---|---:|
| Maple | ALLOW | AC | 2/3 |
| Linden | DENIED | A | 1/4 |
| Ash | DEFER | ABD | 3/4 |
| Ash changed | DENIED | A | 1/4 |
| Birch | ALLOW | D | 1/4 |
| Birch changed | ALLOW | ABC | 3/4 |

Eleven versus 23 bound premise reference occurrences across snapshots
(52.17% fewer). The rule source E1 is not counted in either arm; other
provenance, prompts, hashes and retrieval costs are not measured. This is
not evidence of an equivalent token or latency reduction. Each certificate
is conditional on the fixed policy and its exact admitted premise bindings.
All original evidence and rule alternatives remain available.

Both old certificates fail exact reuse after evidence change. Ash changes
decision; Birch stays ALLOW through a different supporting path after the
attestation is invalidated and source provenance established. Equal verdict,
equal reference union, or equal premise labels alone cannot justify reuse.
Controls reject swapped atom-to-reference bindings, changed reference bytes,
and changed policy identity. In this experiment policy identity hashes the
frozen E1 text and support sets, not a production authority or signature.
The report retains source text SHA-256, per-premise refs, all minimal
certificates and each single-atom alternative that changes the verdict.
A current sufficient certificate is not complete analysis or a guarantee
against multi-atom change.

Reproduce with the pinned research environment:
python -B research/evidence-workspace/certificate_probe.py
and compare to result.json. The existing workspace suite includes exact
archive verification. No external API or inference used.
