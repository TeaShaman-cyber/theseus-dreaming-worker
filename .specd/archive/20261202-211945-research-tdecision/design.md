# Design: research-tdecision

## Non-goals

No production stage, policy promotion, private history, paid API, new store or scheduled service. No changes to pending #178/#179.

## Affected areas

- `research/evidence-workspace/tdecision_probe.py` — bounded public-fixture scorer and replay.
- `research/evidence-workspace/test_tdecision_probe.py` — deterministic contract and negative controls.
- `.github/workflows/tdecision-cpu.yml` — isolated opt-in CPU runner.
- `research/runs/20261202-tdecision/README.md` — research evidence or audit.
- `research/runs/20261202-tdecision/SHA256SUMS` — research evidence or audit.
- `research/runs/20261202-tdecision/attempts.jsonl` — research evidence or audit.
- `research/runs/20261202-tdecision/audit.json` — research evidence or audit.
- `research/runs/20261202-tdecision/cpu.txt` — research evidence or audit.
- `research/runs/20261202-tdecision/disk.txt` — research evidence or audit.
- `research/runs/20261202-tdecision/failed-preflight/README.md` — research evidence or audit.
- `research/runs/20261202-tdecision/failed-preflight/SHA256SUMS` — research evidence or audit.
- `research/runs/20261202-tdecision/failed-preflight/cpu.txt` — research evidence or audit.
- `research/runs/20261202-tdecision/failed-preflight/disk.txt` — research evidence or audit.
- `research/runs/20261202-tdecision/failed-preflight/health.json` — research evidence or audit.
- `research/runs/20261202-tdecision/failed-preflight/llama-binary.sha256` — research evidence or audit.
- `research/runs/20261202-tdecision/failed-preflight/llama-source.txt` — research evidence or audit.
- `research/runs/20261202-tdecision/failed-preflight/llama-version.txt` — research evidence or audit.
- `research/runs/20261202-tdecision/failed-preflight/memory.txt` — research evidence or audit.
- `research/runs/20261202-tdecision/failed-preflight/model-files.sha256` — research evidence or audit.
- `research/runs/20261202-tdecision/failed-preflight/models.json` — research evidence or audit.
- `research/runs/20261202-tdecision/failed-preflight/runtime.txt` — research evidence or audit.
- `research/runs/20261202-tdecision/failed-preflight/server.log` — research evidence or audit.
- `research/runs/20261202-tdecision/failed-preflight/status.txt` — research evidence or audit.
- `research/runs/20261202-tdecision/health.json` — research evidence or audit.
- `research/runs/20261202-tdecision/independent.py` — research evidence or audit.
- `research/runs/20261202-tdecision/llama-binary.sha256` — research evidence or audit.
- `research/runs/20261202-tdecision/llama-source.txt` — research evidence or audit.
- `research/runs/20261202-tdecision/llama-version.txt` — research evidence or audit.
- `research/runs/20261202-tdecision/memory.txt` — research evidence or audit.
- `research/runs/20261202-tdecision/model-files.sha256` — research evidence or audit.
- `research/runs/20261202-tdecision/models.json` — research evidence or audit.
- `research/runs/20261202-tdecision/receipt.jsonl` — research evidence or audit.
- `research/runs/20261202-tdecision/retrieval-selection-audit.json` — research evidence or audit.
- `research/runs/20261202-tdecision/retrieval_selection_audit.py` — research evidence or audit.
- `research/runs/20261202-tdecision/runtime.txt` — research evidence or audit.
- `research/runs/20261202-tdecision/server.log` — research evidence or audit.
- `research/runs/20261202-tdecision/summary.json` — research evidence or audit.
- `research/runs/20261202-tdecision/time.txt` — research evidence or audit.

- `research/evidence-workspace/test_tdecision_archive.py` — exact receipt regression.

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
