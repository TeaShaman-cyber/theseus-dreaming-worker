# Design: research-tdecision

## Non-goals

No production stage, policy promotion, private history, paid API, new store or scheduled service. No changes to pending #178/#179.

## Affected areas

- `research/evidence-workspace/tdecision_probe.py` — bounded public-fixture scorer and replay.
- `research/evidence-workspace/test_tdecision_probe.py` — deterministic contract and negative controls.
- `.github/workflows/tdecision-cpu.yml` — isolated opt-in CPU runner.
- `research/runs/20261202-tdecision/` — original execution receipt and analysis.

## Approach

Use frozen bilingual_nli and translated_local cases and prior #174 joint question semantics. One physical forward per question, optional explicit full-vocabulary retry only for missing label IDs. 54 cases, 108 questions, 216 physical forwards maximum. Official pinned T-Decision GGUF Q8_0 and adapter; build pinned llama.cpp on hosted runner. Text only, four threads, single microbatch, no cache reuse or context shift, flash attention on, 1024 prompt token cap. Verify runtime/model identity and label IDs, raw log probabilities, normalized probabilities and label mass; retain exact request and prompt identities, actual calls, latency and resource receipts. Ties defer. Reuse deterministic policy and score by language and class; preserve partial outcomes and independently replay. No fitting thresholds on reused test data.

## Key decisions

Separate relation and sufficiency, no semantic authority from either. Historical comparator results not simultaneous. Q8 versus Hindsight FP32 is a confound; no controlled runtime-speed claim. Use existing research issue.

## Trade-offs

Tiny authored diagnostic; no independent qualification. Build cost and CPU runtime initially unknown. Later retrieval composition requires separate held-out comparison.

## Spec impact

No-op deltas.

## Testing

Red/green exact question identity, missing label rejection, score normalization, ties, false decisive counts, bounded retries, partial replay.
