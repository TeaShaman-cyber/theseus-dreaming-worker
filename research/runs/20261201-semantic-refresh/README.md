# Conditional semantic interpretation refresh (#97)

Research only, using 26 authored snapshots of independent obligations A/B/C
and fixed manual labels. No real history, model inference, production cache,
new tool permissions, or external provider work. Inspired by Model Usage Lab
#30/#31 at 86591c5d3841d64854559ea7b3d9271e74fe3498, especially the missing-edge
control, revision-scoped QA and explicit UNKNOWN coverage.

All arms share existing prepare/admission and an independent fixture graph
projection. The supplied snapshot is treated as the expected eligible roster:
exact source IDs AND atom-to-source links must match, subject and revision
must match, and coverage must be COMPLETE. Four incomplete/stale/wrong-scope
snapshots block all interpretation and clear the synthetic cache. This is
agreement within a supplied snapshot, not proof of real corpus completeness.
A missing source in both the graph and input would not be detectable here.

Each independent semantic request contains the atom, question, complete
eligible source objects in their input order, exact context including now
and maxAge, and explicit extractor/query/prompt/model/runtime version labels.
The whole arm additionally binds the full supplied snapshot. Local reuse
requires matching exact serialized request SHA-256, with deterministic
admission on reuse. Only the immediately previous admitted candidate per atom
is retained; no persistent cache. The cited-only negative control checks
previously cited source objects but ignores new uncited sources and version
changes. A stale hit is a reuse under a changed exact local request identity,
not necessarily an observed wrong semantic value.

The scripted interpreter returns the preauthored gold premise for each
requested atom. Gold and fixture case ID are absent from its request. It is
not a model and its labels are not independently validated on real evidence.

| Arm | Requests | Hits | Stale hits | Rejected candidates | Blocked snapshots | Gold premise mismatches |
|---|---:|---:|---:|---:|---:|---:|
| Full | 42 | 0 | 0 | 0 | 4 | 0 |
| Cited only | 18 | 24 | 13 | 1 | 4 | 1 |
| Whole snapshot | 38 | 4 | 0 | 0 | 4 | 0 |
| Local exact | 30 | 12 | 0 | 0 | 4 | 0 |

Local exact reuse reduces scripted interpretation requests by 28.57% relative
to full; no token, cost, runtime or LLM quality claim. It skips unrelated
revision and typed-only changes, refreshes the affected atom when counterevidence
appears or source bytes change, invalidates on interpretation version or exact
time change, and stops on incomplete graph or scope. The cited-only arm
attempts a stale A candidate after a new contradiction appears; admission
rejects its incomplete reference set. Twelve other stale hits have no gold
mismatch in this sequence. The negative control is not a recommended strategy.

Separate tests show that adding counterevidence can change ALLOW to DEFER
without changing old source bytes; swapped atom-to-source bindings with
the same flat roster must block. Another scripted version-change control
demonstrates a stale but schema-valid candidate with unchanged references:
admission cannot detect semantic drift solely from reference validity.
An intentionally wrong, correctly bound candidate can also pass admission
and be reused; exact key equality is NOT truth or independent revalidation.

The scope is independent synthetic questions, not equivalence to the
previous batched model prompt. Real semantic tasks may interact across
atoms; do not project arbitrary text to atom-local context without evidence.
Version labels are fixture identities, not real provider model fingerprints.
Actual deployment would need exact rendered prompt/route/decoder identity,
source/extractor completeness, accepted evidence gating and independent
validation. Time is conservatively bound exactly; avoiding refresh solely
due to clock changes needs a separate proven temporal contract.

Reproduce from repository root:
node --input-type=module -e "import {report} from './research/evidence-preparation/semantic-refresh.mjs';console.log(JSON.stringify(report(),null,2))"
Compare result.json and SHA256SUMS. Existing evidence-preparation test suite
runs the exact archive replay and all negative controls.
