# Design: repair-hindsight-sufficiency-qa

## Non-goals

No inference, production stage, policy changes or archive rewriting.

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

This fresh native archive supplements the incomplete affected-file list in
20261201-032845-research-hindsight-sufficiency, preserving its original
validation hashes and execution provenance. Share the existing header,
summary and completion validation in one verifier, parameterized by exact
protocol header, roster count and scorer. Share the CLI exit contract.
Preserve existing bounded CPU execution, response journals and offline
replay bytes. Do not waive Sonar or Codex checks.

## Key decisions

No hand-edited archived lifecycle metadata. No changes to original model
receipts or claims.

## Trade-offs

One small shared verifier rather than duplicate validation.

## Spec impact

No-op deltas.

## Testing

Existing exact archive replay plus strict type and partial CLI controls;
all workspace tests; server duplication and exact-head review.
