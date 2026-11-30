# Design: research-relation-specialization

## Non-goals

No production model stage, new agent framework, autonomous agent coordination,
private history or inference API spend.

## Affected areas

- research/evidence-workspace/relation_specialization.py: authored triples, requests, receipt and comparison.
- research/evidence-workspace/test_relation_specialization.py: offline scoring and adverse receipt controls.
- .github/workflows/evidence-workspace-cpu.yml: explicit additional research branch/marker using existing CPU setup.
- research/runs/20261201-relation-specialization/: frozen protocol outcome and original receipts.

## Approach

Four triples of synthetic claim/evidence pairs, one support, contradiction and
neutral each. Same pair and explicit scope/role metadata in all arms. Unary
ternary S/C/N query versus independent yes/no support and contradiction queries;
X abstention in each, invalid or dual yes split result unresolved. All calls use
identical relation definitions; task instruction and response alphabet change
by design (not isolated prompt or decoding effects). Rotate three call orders;
no answer from another call enters a request. Deterministic scoped exact-text
match baseline abstains on remaining cases. Score exact relation, contradiction
recall, nonneutral false positives, invalid/incomplete cells and all input/output
tokens including failures. Fixed authored labels absent from requests; no claims
of independent human labels or real corpus performance.

Reuse pilot.call_model, validation, strict JSON and fixed loopback. Existing
pinned Phi4 Q4_K_M/llama.cpp, CPU hosted runner, 36 sequential calls max, 4096
input/8 output, 120s per call, 20min job, no retries, stop first transport or
accounting failure. Exact source/fixture/request hashes, append receipts, offline
replay and independent score controls. Explicit research branch+commit marker.
Do not rerun inference for archive or QA changes.

## Key decisions

Only a first classification operation, not a five-stage mandatory pipeline.
A combined result from two independent queries is not agreement or evidence truth.

## Trade-offs

Tiny authored English set; binary and ternary response alphabets differ.
Always-no and majority baselines reported; no general superiority inference.

## Spec impact

No-op deltas; preserve bounded failures, evidence provenance and independent analysis.

## Testing

Red/green, known fake predictions, exact roster/identity, conflict and partial receipt
controls, existing hosted verifier and exact archive replay.
