# Design: matched packet QA

## Non-goals

No general retrieval or semantic truth benchmark, automatic routing,
paid fallback, production change or new authority.

## Approach

Twelve fixed questions: eight common answerable facts, two deliberately
omitted details, two unknowns in both arms. Expanded archive contains
full selected historical receipt/readback/observation files, not original
scientific datasets. Compact arm is the exact #204 packet. Identical
system instruction, question order, model and native generation ceiling.
Return exact values or UNKNOWN plus brief reasons. Score value correctness
against pre-frozen per-arm answers; inspect reasons separately. Unknown
on omitted detail is proper abstention, not equivalent to factual coverage.
Literal Particle free route, current quota/pricing guard, two serial
requests, no retry. Reuse earlier qualified streaming transport and private
capture custody. Freeze both requests and rubric before calls. Preserve
provider accounting, terminal status, raw digest and final response.
Independent discovery and semantic support remain separate.

## Affected areas

- research/runs/20261204-native-packet-matched-qa/
- research/evidence-workspace/test_native_packet_matched_qa.py

## Key decisions

Fixed scopes from prior experiments; no independent held-out claim.
Two batched calls measure aggregate reported tokens and request duration,
not per-question costs or causal performance. #204 dependency pending;
no promotion before parent accepted.

## Trade-offs

One realization per arm, sequential hosted load, answerable details
different by design. Only simple scoped facts, not general dreaming.

## Spec impact

No-op deltas.

## Testing

Exact paired request invariant; no answer key in payload; roster and
strict answer schema; explicit unknown; malformed/incomplete response
not accepted. Existing research QA and frozen raw capture readback.
