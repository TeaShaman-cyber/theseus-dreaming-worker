# Design: research-hindsight-sufficiency

## Non-goals

No production stage, model selection, real history, paid API, new authority
or external issue publication.

## Affected areas

- `.github/workflows/evidence-workspace-cpu.yml` — exact research or workflow coverage.
- `.github/workflows/hindsight-decision-cpu.yml` — exact research or workflow coverage.
- `research/evidence-workspace/hindsight_decision_probe.py` — exact research or workflow coverage.
- `research/evidence-workspace/hindsight_sufficiency.py` — exact research or workflow coverage.
- `research/evidence-workspace/test_hindsight_sufficiency.py` — exact research or workflow coverage.
- `research/evidence-workspace/test_hindsight_sufficiency_archive.py` — exact research or workflow coverage.
- `research/runs/20261201-hindsight-sufficiency/README.md` — exact research or workflow coverage.
- `research/runs/20261201-hindsight-sufficiency/SHA256SUMS` — exact research or workflow coverage.
- `research/runs/20261201-hindsight-sufficiency/audit.json` — exact research or workflow coverage.
- `research/runs/20261201-hindsight-sufficiency/cpu.txt` — exact research or workflow coverage.
- `research/runs/20261201-hindsight-sufficiency/disk.txt` — exact research or workflow coverage.
- `research/runs/20261201-hindsight-sufficiency/independent.py` — exact research or workflow coverage.
- `research/runs/20261201-hindsight-sufficiency/memory.txt` — exact research or workflow coverage.
- `research/runs/20261201-hindsight-sufficiency/model-files.sha256` — exact research or workflow coverage.
- `research/runs/20261201-hindsight-sufficiency/receipt.jsonl` — exact research or workflow coverage.
- `research/runs/20261201-hindsight-sufficiency/runtime.txt` — exact research or workflow coverage.
- `research/runs/20261201-hindsight-sufficiency/summary.json` — exact research or workflow coverage.
- `research/runs/20261201-hindsight-sufficiency/time.txt` — exact research or workflow coverage.

## Approach

36 existing EN/RU cases, three arms per case (relation only, sufficiency
only, both together); rotate ordering. State identical across arms; ask
whether claim is true or false, give same primary evidence. Use the
upstream three ordered sufficiency levels and instructions; retain prior
relation criteria. Shared-state text framing differs from prior JSON
baseline, so compare fresh matched arms rather than attributing historical
changes to batching. Argmax full with decisive relation gives candidate S/C;
anything else DEFER, not a proven neutral truth. Separate sufficiency
accuracy for S/C vs N, false full, retained correct decisive, false decisive,
coverage, errors, tokens, latency and joint versus single disagreement.
Ties defer. Record exact request hashes and responses, output zero tokens.
Same pinned model/runtime route, four CPU threads, 1024 tokens per request,
108 calls maximum, 600s inference cap and 20min job cap. No retries, no
threshold tuning. Preserve partial receipts. Record runtime versions;
transitive wheel hashes not yet locked. Compare upstream code by exact SHA.

## Key decisions

Use Score, not arbitrary confidence threshold; no claim that shared slots
are independent. Neither result authorizes truth. Reused synthetic fixture
only diagnostic.

## Trade-offs

Tiny authored bilingual set. Partial and none not separately annotated;
binary sufficient label only. Runtime comparison may vary by CPU.

## Spec impact

No-op deltas.

## Testing

Red/green request shape, exact paired input, finite normalized score,
partial and conflicting verdict behavior, exact receipt replay.
