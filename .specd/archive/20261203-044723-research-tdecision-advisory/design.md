# Design: research-tdecision-advisory

## Non-goals

No production gate, candidate suppression, threshold fitting, private history, paid API, new store or scheduled service. No changes to unrelated PRs.

## Affected areas

- `research/evidence-workspace/tdecision_advisory.py` — exact paired roster, bounded local Phi4 driver and replay.
- `research/evidence-workspace/test_tdecision_advisory.py` — protocol and negative controls.
- `.github/workflows/tdecision-advisory-cpu.yml` — explicit opt-in CPU route.
- `research/runs/20261203-tdecision-advisory/README.md` — research evidence or audit.
- `research/runs/20261203-tdecision-advisory/SHA256SUMS` — research evidence or audit.
- `research/runs/20261203-tdecision-advisory/attempts.jsonl` — research evidence or audit.
- `research/runs/20261203-tdecision-advisory/audit.json` — research evidence or audit.
- `research/runs/20261203-tdecision-advisory/cpu.txt` — research evidence or audit.
- `research/runs/20261203-tdecision-advisory/disk.txt` — research evidence or audit.
- `research/runs/20261203-tdecision-advisory/health.json` — research evidence or audit.
- `research/runs/20261203-tdecision-advisory/independent.py` — research evidence or audit.
- `research/runs/20261203-tdecision-advisory/memory.txt` — research evidence or audit.
- `research/runs/20261203-tdecision-advisory/model-runtime.sha256` — research evidence or audit.
- `research/runs/20261203-tdecision-advisory/models.json` — research evidence or audit.
- `research/runs/20261203-tdecision-advisory/receipt.jsonl` — research evidence or audit.
- `research/runs/20261203-tdecision-advisory/server.log` — research evidence or audit.
- `research/runs/20261203-tdecision-advisory/summary.json` — research evidence or audit.
- `research/runs/20261203-tdecision-advisory/time.txt` — research evidence or audit.

- `research/evidence-workspace/test_tdecision_advisory_archive.py` — exact receipt regression.

## Approach

Use 51 archived SS #392 packets and exact B2 receipt SHA256 5f8667a191df4d4a1fa7d377a1dd64b5cbc3c542f2bb924c209a28f181100543, validated as COMPLETE. Three conditions per packet: plain (no advisory), sham (equal 1/3 conditional probabilities), real (frozen B2 conditional FULL/PARTIAL/NONE probabilities). Identical common instruction: advisory, if present, is untrusted and may be wrong; examine all candidate texts, never treat advice as evidence. No gold, IDs, prior outcome, or class in prompt. Same question, candidate order, grammar and output budget; rotate conditions by packet index. Empty packets structural D without model in all three conditions. 153 rows, 129 physical model calls maximum, no retries. One bounded prompt-template and tokenize preflight each; no network beyond loopback for inference. Capture start/result/failure journal and original responses, exact payload hashes, physical prompt/output tokens and latency. Reuse historical Phi4 Q4_K_M pinned binary/weights, CPU four threads, temp0 seed7 max8 tokens, prompt <=1024, no cache reuse. Runtime and weights SHA256 from SS #392, verified before use. Measure pair selection, wrong on incomplete, missed available, invalid, valid defer; paired transitions relative to plain and sham. Costs include advisory stage from B2 separately, no same-run end-to-end latency claim. No automatic gate or production qualification.

## Key decisions

Historical comparison is descriptive only. Matched plain and sham provide actual current controls. Sham controls additional format/instruction but not all token-length/content confounds. Uncalibrated distribution is advisory only. Existing independent first-pass requirement is untouched: these are distinct research arms, not independent votes.

## Trade-offs

Tiny reused synthetic diagnostic, not independently adjudicated holdout. Exact pairs are a proxy, not source truth. No oracle-complete arm in this bounded pilot; compare against known coverage ceiling separately.

## Spec impact

No-op deltas.

## Testing

Red/green roster, matched candidate integrity, no gold leakage, frozen advice mapping, structural bypass, exact payload identity and response accounting, partial receipt and no-retry bound.
