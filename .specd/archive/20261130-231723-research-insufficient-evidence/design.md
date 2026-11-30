# Design: research-insufficient-evidence

## Non-goals

No agent framework, production model stage, private history, paid API or authority change.

## Affected areas

- research/evidence-workspace/insufficient.py: new frozen pairs, guarded and original prompts, receipt replay.
- research/evidence-workspace/test_insufficient.py: deterministic baseline, scoring and adverse receipts.
- .github/workflows/evidence-workspace-cpu.yml: explicit new branch and execution marker.
- research/runs/20261201-insufficient-evidence/: original receipt and independent audit.

## Approach

Twelve new synthetic pairs (3 support, 3 contradiction, 6 neutral); two explicit exclusions from scope/role metadata, remaining ten require semantic classification in this restricted baseline. Neutral includes incomplete observation, conditional, ambiguous and nondecisive evidence. Compare original unified prompt to a prompt that checks whether neither proposition is established first. Same evidence, model, alphabet SCNX, seed and output cap; no interaction between calls. Alternate call order on residual pairs; original runs all twelve, guarded runs only ten. Report end-to-end accuracy, neutral false nonneutral, contradiction recall, abstentions, token totals and paired residual scores. Explicit metadata gate is conditional on supplied authoritative fixture metadata; not real source authentication. No omission-as-absence. Stop first transport/accounting failure; malformed output remains partial, X valid abstention. Preserve all receipts and replay request identity. Pin protocol header, reuse existing hosted CPU transport with exact same weights/runtime. Maximum 22 calls, 4096/8 input/output caps, existing timeout bounds. Independent scoring from frozen rows. No retries or rerun on archive push.

## Key decisions

Compare whole relation task, not binary decomposition. Prompt and gate effects separated on matched residual set. No tuning on new model outputs before execution.

## Trade-offs

Tiny authored English set, not human-independent labels; neutral-first instruction may bias responses. No general accuracy or deployment inference.

## Spec impact

No-op deltas; preserve evidence provenance and bounded failures.

## Testing

Red/green, known predictions, explicit exclusions, malformed and partial receipt controls, exact archive replay and existing hosted QA.
