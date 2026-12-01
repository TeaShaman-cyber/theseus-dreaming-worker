# Design: research-translated-local-models

## Non-goals

No production stage, real history, new service, paid inference, model qualification, or authority change.

## Affected areas

- research/evidence-workspace/translated_local.py: frozen translation mapping, shared DeBERTa/Hindsight execution, paired score.
- research/evidence-workspace/test_translated_local.py: receipt and mapping controls.
- research/evidence-workspace/hindsight_sufficiency.py: reuse bounded CPU execution helper; preserve prior protocol.
- .github/workflows/hindsight-decision-cpu.yml: explicit opt-in CPU experiment.
- research/runs/20261201-translated-local/: original receipts and comparison.

## Approach

Read the exact frozen #176 translation by SHA, derive 18 translated pairs with original case IDs and labels. Same pinned AVX2 DeBERTa local CPU and Hindsight 1127 joint Choice/Score hosted CPU. One forward pass each, no retry or threshold tuning. Existing historical RU/EN controls from #172 and #174; not simultaneous. Preserve raw logits/distributions, request and fixture identity, resource observations and exact replay. Compare per-class accuracy for DeBERTa, candidate/defer policy for Hindsight, paired gains and regressions. Neutral is not equivalent to evidence truth. Reused authored sample only. No retranslation or private data. Existing bounded runner, no new service.

## Key decisions

Only translated arm new: enough to compare pinned models to exact historical inputs, not claim timing parity. No custom translator training or deployment in this change.

## Trade-offs

Historical controls and small authored sample; environment/hardware variation, no held-out qualification.

## Spec impact

No-op deltas.

## Testing

Red/green, translation identity, exact roster, complete/partial receipts, historical replay and independent paired audit.
