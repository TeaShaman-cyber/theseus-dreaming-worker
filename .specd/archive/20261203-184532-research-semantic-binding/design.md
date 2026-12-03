# Design: research-semantic-binding

## Non-goals

No free-form JSON, automatic authority, private data, production fallback, paid inference, new services or general NLP.

## Affected areas

- `research/evidence-workspace/semantic_binding.py` — candidate enumeration and bounded choice protocol.
- `research/evidence-workspace/test_semantic_binding.py` — exact spans, negative controls and replay.
- `.github/workflows/tdecision-cpu.yml` — explicit opt-in route.
- `research/runs/20261203-semantic-binding/fixture.json` — fresh labels and prior source pin.
- `research/runs/20261203-semantic-binding/candidates.json` — pre-outcome exact roster.
- `research/runs/20261203-semantic-binding/baselines.json` — frozen deterministic controls.
- `research/runs/20261203-semantic-binding/README.md` — research evidence or audit.
- `research/runs/20261203-semantic-binding/SHA256SUMS` — research evidence or audit.
- `research/runs/20261203-semantic-binding/attempts.jsonl` — research evidence or audit.
- `research/runs/20261203-semantic-binding/audit.json` — research evidence or audit.
- `research/runs/20261203-semantic-binding/cpu.txt` — research evidence or audit.
- `research/runs/20261203-semantic-binding/disk.txt` — research evidence or audit.
- `research/runs/20261203-semantic-binding/health.json` — research evidence or audit.
- `research/runs/20261203-semantic-binding/independent.py` — research evidence or audit.
- `research/runs/20261203-semantic-binding/llama-binary.sha256` — research evidence or audit.
- `research/runs/20261203-semantic-binding/llama-source.txt` — research evidence or audit.
- `research/runs/20261203-semantic-binding/llama-version.txt` — research evidence or audit.
- `research/runs/20261203-semantic-binding/memory.txt` — research evidence or audit.
- `research/runs/20261203-semantic-binding/model-files.sha256` — research evidence or audit.
- `research/runs/20261203-semantic-binding/models.json` — research evidence or audit.
- `research/runs/20261203-semantic-binding/receipt.jsonl` — research evidence or audit.
- `research/runs/20261203-semantic-binding/runtime.txt` — research evidence or audit.
- `research/runs/20261203-semantic-binding/server.log` — research evidence or audit.
- `research/runs/20261203-semantic-binding/summary.json` — research evidence or audit.
- `research/runs/20261203-semantic-binding/time.txt` — research evidence or audit.

## Approach

72 exact #186 records plus 24 fresh bilingual records (12 semantic families). Author-labeled, visible challenge, not independently adjudicated. Strict grammar first, unchanged; residual lexical candidate enumeration uses explicit revision, metric, comparator cues and point/range quantities with exact original character spans. Map only explicit supported units and decimal comma. Cross-product candidate generation deliberately overapproximates; never treats candidates as actual assertions. No scope/quantity inference for missing lexical fields. Cap 12 candidates (overflow -> unbound, not truncated). Preserve distinct span occurrences. Exact-field gold does not independently establish correct semantic span association. No model when strict bound, zero candidates or overflow. Otherwise choose a single candidate or DEFER via existing pinned T-Decision adapter/readout; 52 logical questions, at most 104 physical forwards after frozen roster preflight, 1024 prompt tokens, one missing-label retry only. Freeze roster before inference. No threshold fitting, no retries for semantics. Compare strict alone, first candidate, oracle coverage and actual selection across same records and existing 13 pairs. Measure missed available separately from absent candidate, unsafe acceptance, wrong binding and complete/partial/unassessed downstream state. Exact source/provenance checks constrain values but cannot establish whether a sentence asserts the proposition.

## Key decisions

Candidate choice rather than free JSON. Explicit DEFER is always present. Prompt sees whole original source and candidate field/spans, not gold or historical outcomes. Retain all source metadata. Use the existing exact scoped predicate; no admission gate.

## Trade-offs

Tiny authored visible corpus, correlated translations, reused retrospective controls. Candidate coverage and semantic selection are separate. No claim of independent holdout or calibrated confidence.

## Spec impact

No-op deltas.

## Testing

Red/green provenance, candidate bounds, gold isolation, structural bypass, exact journal and raw scores, deterministic replay; original historical fixtures unchanged.
