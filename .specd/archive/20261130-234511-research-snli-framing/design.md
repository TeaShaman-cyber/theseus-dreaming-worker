# Design: research-snli-framing

## Non-goals

No production stage, new agents, paid API, private data, or model selection.

## Affected areas

- research/evidence-workspace/snli_framing.py: frozen prompts, requests and paired scores.
- research/evidence-workspace/test_snli_framing.py: request isolation, receipt and metric controls.
- .github/workflows/evidence-workspace-cpu.yml: explicit bounded branch/marker.
- research/runs/20261201-snli-framing/: original receipt, independent score and archive replay.

## Approach

Use the exact existing 30 SNLI cases and model/runtime/seed/SCNX grammar.
Plain NLI instruction defines all three relations symmetrically and X.
Arm original keeps previous evidence/claim/scope/role JSON packet.
Arm guarded keeps only premise/hypothesis text in JSON, same instruction
with a common mapping for both field conventions. Labels never enter
requests. Alternate order on the matched pairs. No additional gate.
Use existing frozen protocol helpers, 60 calls max, 4096/8 input/output,
120s request timeout and 20min job bound, stop transport/accounting failure,
no retries. Compare per-class accuracy, false nonneutral, contradiction
recall, paired outcomes, all tokens and latency. Compare older predictions
as historical controls, not simultaneous reruns. Score independently from
frozen source labels. Freeze prompt, fixture and source before execution.

## Key decisions

Internal arm IDs original/guarded are only reused for existing scorer;
neither arm introduces a gate. Field names and metadata removal are
confounded by design. Same already inspected sample is diagnostic only.

## Trade-offs

Tiny balanced public benchmark; training contamination unknown. Neither
matching grammar nor model accuracy validates real evidence authority.

## Spec impact

No-op deltas; preserve bounded failures and evidence provenance.

## Testing

Red/green on request parity, packet stripping, score/receipt completeness,
independent audit, original archive regression and exact replay.
