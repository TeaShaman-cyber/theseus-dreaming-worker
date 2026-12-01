# Design: research-bilingual-nli

## Non-goals

No production stage, model selection, real history, paid API, new service or authority.

## Affected areas

- research/evidence-workspace/nli_encoder.py: parameterize existing offline and execution helpers without changing frozen prior protocol.
- research/evidence-workspace/bilingual_nli.py: frozen authored paired fixture, score and replay.
- research/evidence-workspace/test_bilingual_nli.py: matched labels, identity and scoring tests.
- research/runs/20261201-bilingual-nli/: original receipt, independent score and limitations.

## Approach

Six topics (time, quantified check, numeric threshold, actor, conditional action, scope within text), one support, contradiction and neutral example each, in English and Russian. Same language-pair intent and gold label, authored translations rather than independently human annotated. All supplied metadata eligible; scope within text remains a semantic task. Alternate language order in successive pairs. Same exact DeBERTa ONNX, two CPU threads, hash-pinned dependencies, fixed private scratch, 36 passes, no truncation/retries/tuning. Record original logits and input IDs; score language/class accuracy and pair agreement, distinguish wrong agreement from correct agreement. Existing fixed model file identity and output mapping. Old archive replay unchanged. Independent score over frozen labels, no source authority inference.

## Key decisions

Compare new domain examples and language transfer on one model before considering multilingual alternatives. No threshold selection from these outcomes.

## Trade-offs

Small synthetic dataset, translations authored by same assistant, not a population estimate or independent human labels.

## Spec impact

No-op deltas; preserve bounded execution and evidence separation.

## Testing

Red/green, exact prior receipt replay, paired fixture identity and gold, incomplete or malformed receipts, exact archive replay.
