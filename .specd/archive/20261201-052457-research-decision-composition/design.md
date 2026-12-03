# Design: research-decision-composition

## Non-goals

No inference calls, live cascade timing, production adoption, training, or acceptance authority.

## Affected areas

- `research/evidence-workspace/decision_composition.py` — exact archived matching and fixed scoring.
- `research/evidence-workspace/test_decision_composition.py` — exhaustive policy controls and archive replay.
- `research/runs/20261201-decision-composition/result.json` — deterministic result.
- `research/runs/20261201-decision-composition/README.md` — provenance and interpretation.

## Approach

Use independently replayed XNLI and authored bilingual archives. Keep datasets separate, all three arms, exact case identities and gold labels. Encoder S/C otherwise DEFER. Judge joint existing candidate rule. Encoder with judge full sufficiency only; stricter agreement requires judge full sufficiency and same relation. No thresholds or optimization. Count correct decisive, false decisive, neutral deferred, decisive deferred and paired changes relative to encoder/judge. Simulated cascade skips judge on encoder N/tie; report calls and actual archived input-token subset when available, not live speed/cost. Hindsight only on authored cases; XNLI not available. Shared wrong agreement must remain visible. Explicitly distinguish benchmark labels from source truth. Freeze source identities; source/translation equivalence limited to existing archived witnesses.

## Key decisions

Compare fixed rules with same archived independent observations; no new model requests.

## Trade-offs

Retrospective diagnostic, reused sample, not a held-out test of composition; NLI is not real-world source sufficiency. No guarantee that a sequential live cascade has the same outputs.

## Spec impact

No-op deltas.

## Testing

Red/green, exhaustive finite truth table including ties; exact archive replay and independent metric identities.
