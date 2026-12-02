# Design: research-tdecision-pairs

## Non-goals

No production stage, policy promotion, private history, paid API, new store or scheduled service. No changes to unrelated pending PRs.

## Affected areas

- `research/evidence-workspace/tdecision_pairs.py` — public archive, exact request, bounded driver and replay.
- `research/evidence-workspace/test_tdecision_pairs.py` — deterministic contract and controls.
- `.github/workflows/tdecision-cpu.yml` — reuse pinned CPU route, explicit branch opt-in.
- `research/runs/20261203-tdecision-pairs/README.md` — research evidence or audit.
- `research/runs/20261203-tdecision-pairs/SHA256SUMS` — research evidence or audit.
- `research/runs/20261203-tdecision-pairs/attempts.jsonl` — research evidence or audit.
- `research/runs/20261203-tdecision-pairs/audit.json` — research evidence or audit.
- `research/runs/20261203-tdecision-pairs/cpu.txt` — research evidence or audit.
- `research/runs/20261203-tdecision-pairs/disk.txt` — research evidence or audit.
- `research/runs/20261203-tdecision-pairs/health.json` — research evidence or audit.
- `research/runs/20261203-tdecision-pairs/independent.py` — research evidence or audit.
- `research/runs/20261203-tdecision-pairs/llama-binary.sha256` — research evidence or audit.
- `research/runs/20261203-tdecision-pairs/llama-source.txt` — research evidence or audit.
- `research/runs/20261203-tdecision-pairs/llama-version.txt` — research evidence or audit.
- `research/runs/20261203-tdecision-pairs/memory.txt` — research evidence or audit.
- `research/runs/20261203-tdecision-pairs/model-files.sha256` — research evidence or audit.
- `research/runs/20261203-tdecision-pairs/models.json` — research evidence or audit.
- `research/runs/20261203-tdecision-pairs/receipt.jsonl` — research evidence or audit.
- `research/runs/20261203-tdecision-pairs/runtime.txt` — research evidence or audit.
- `research/runs/20261203-tdecision-pairs/server.log` — research evidence or audit.
- `research/runs/20261203-tdecision-pairs/summary.json` — research evidence or audit.
- `research/runs/20261203-tdecision-pairs/time.txt` — research evidence or audit.

- `research/evidence-workspace/test_tdecision_pairs_archive.py` — exact receipt regression.

## Approach

Read the exact frozen SS #392 public retrieval and agent summaries already retained in phase A (hashes checked). Reuse original candidate order, top-five budget and arm rotation. Exclude exact lexical control as before; retain absent-topic control. Question and numbered candidate texts only in model state; enumerate distinct unordered pairs by positions and DEFER last; no gold or old agent output in request. Under two candidates: deterministic DEFER without inference. Three arms × 17 packets; 43 logical questions, 86 physical forwards maximum, eight deterministic rows. Ties defer. Fixed prompt <=1024 tokens and runtime settings as phase A. One explicit retry for incomplete label IDs only. Retain raw selected logprobs, exact prompt/request identities and physical call journal. Compare complete/incomplete and EN/RU/absent outcomes, correct selection, wrong pair, valid defer, missed available, and cost. Historical comparator not simultaneous, different output grammar and framing. No thresholds fitted, no changes to evidence eligibility or authority.

## Key decisions

One choice among at most eleven labels instead of generative pair serialization; deterministic no-candidate gate. No unconditional probability calibration claim. Phase A low label mass remains unresolved.

## Trade-offs

Tiny authored corpus, reused diagnostic not held-out qualification. Fixed option order may bias results; later independent heldout and order control.

## Spec impact

No-op deltas.

## Testing

Red/green roster and exact input identity, no gold leakage, pair enumeration, deterministic bypass, receipt identity, probability replay, bounds, tie and incomplete-packet outcomes, no unneeded retries.
