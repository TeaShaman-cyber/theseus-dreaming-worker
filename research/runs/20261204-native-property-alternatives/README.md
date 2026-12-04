# Preserve alternative typed interpretations (#190)

Offline structured calibration. Author-labeled fixture frozen at
bb2df12a8080e08975d930c01c0cb426978480f9 before implementation. This is not
independent gold or a natural language binding benchmark.

The fixed verified ten-key catalogue and typed constraint guard are reused.
Every supplied interpretation remains visible: one supported key, multiple
supported keys, no supported key within the catalogue, or unresolved.
A conditional common key is returned only if the supplied roster is declared
complete and every branch is bound to the same singleton exact key. The
complete-roster declaration is an input assumption, not proof of semantic
completeness. Both CALLER_TYPED and PROPOSED origins are research-only;
no execution or promotion authority is granted. Distinct identities remain
separate even if the actual property values are equal. A damaged catalogue
fails explicitly instead of pretending that unsupported properties do not exist.

18 fresh structured cases, five labeled common keys and thirteen abstentions:

| Method | Correct common key | Premature/wrong choice | Missed common key | Correct abstention |
|---|---:|---:|---:|---:|
| First supported singleton | 5 | 9 | 0 | 4 |
| Intersection of nonempty branches | 5 | 6 | 0 | 7 |
| Preserve all branches | 5 | 0 | 0 | 13 |

All branch states and expected conditional common keys match the frozen
labels. Reversing branch order changes the first-singleton output in three
cases; it changes neither the conditional common key nor diagnostic union
in any case. This is a finite empirical contract check, not a proof over
arbitrary input or a comparison of model accuracy. The labels implement
the declared engineering policy, so this is not evidence that that policy
is optimal for actual user intent.

Retrospective C21: manually supplied lifecycle and artifact branches remain
NO_SUPPORTED_KEY and SINGLE_SUPPORTED_KEY respectively. No common key.
The earlier erroneous single-clause parser receipt remains unchanged.
Separate real-data counterexample: R04 and C15 requirements.lock share the
same SHA256 but have different scoped identities; the exact-key agreement
rule refuses to collapse them. No new model calls, no production adoption.

Next research question: how to generate bounded proposed alternatives from
unrestricted text and explicitly represent incomplete interpretation coverage.
The conditional resolver cannot prove that a proposed roster is complete.

Replay: Node 22 `node research/runs/20261204-native-property-alternatives/resolve.mjs`
emits two existing verifier messages then JSON identical to report.json.
Six focused tests and 606/606 full JS tests pass. No dependency added.
