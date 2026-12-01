# Design: research-hindsight-decision

## Non-goals

No production stage, private history, paid API, new service, or authority change.

## Affected areas

- research/evidence-workspace/hindsight_decision_probe.py: frozen requests and score.
- research/evidence-workspace/test_hindsight_decision_probe.py: deterministic receipt tests.
- .github/workflows/hindsight-decision-cpu.yml: explicit one-shot hosted CPU job.
- research/runs/20261201-hindsight-decision/: original receipt and environment evidence.

## Approach

Same 36 bilingual cases as #172; one typed choice S/C/N, same evidence/claim
direction, equal option definitions. Gold absent from input. No tuning.
Pinned upstream revision, weight and tokenizer checksums, exact source
manifest. Official local DecisionModel, CPU float32, four threads, request
limit 1024, 36 calls max, no retry. Hosted read-only runner, no persisted
credentials or secrets passed to vendor model, no network during inference
at library level. Exact top-level runtime pins where available; capture full
resolved environment, not yet a hash-locked transitive runtime. Preserve
each attempt and final scores, per class/language, pair identity, probabilities,
token count, time, peak RSS. Compare with prior DeBERTa on same pairs; no
controlled speed ratio. Stop first malformed response or transport failure.
20-minute job limit. Upload partial receipts even on failure. No automatic
rerun after archive changes.

## Key decisions

Use CPU Transformers backend rather than a GPU server; no installation of
Hindsight memory service. Public benchmark text only. Prior branch remains
unmerged; no promotion until parent gates pass.

## Trade-offs

Tiny authored bilingual set; Russian not listed among supported languages.
Probabilities do not establish truth; no model qualification.

## Spec impact

No-op deltas; preserve bounded execution and evidence separation.

## Testing

Red/green, request and probability validation, exact label score, partial
outcome and archived DeBERTa comparison.
