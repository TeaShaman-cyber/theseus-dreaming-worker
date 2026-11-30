# SNLI framing diagnostic (#166)

Frozen source 81dfb3281cfedd4134a63cf91979ba7755f362e9.
GitHub Actions run 46539556806 attempt 1, both jobs SUCCESS.
Artifact 15435916384, ZIP SHA256
4bf36b62c6b18ef01db850cca5d2f783911a03ddb4f909c718240302391786df.
All ten original payload hashes verified; independent audit reproduced
the exact scores. Shared deterministic/simulated JSON is earlier typed
workspace evidence, not this model measurement.

Same 30 already inspected SNLI rows, same pinned Phi4 Q4_K_M/llama.cpp,
same SCNX grammar and seed as #169. One symmetric necessity-based prompt.
Arm original retains the exact earlier engineering JSON packet. Arm guarded
contains only premise/hypothesis; field naming and removal of metadata
are confounded. Neither arm has a gate. No gold in requests, no retries,
private history, paid inference API, or production stage. All 60 requests
returned valid transport, accounting and output. Historical rows below
are archived comparison results, not simultaneous replication.

| Measure | Prior original | Prior insufficiency-first | Plain full packet | Plain pair |
|---|---:|---:|---:|---:|
| Correct | 17/30 | 15/30 | 18/30 | 15/30 |
| Entailment | 7/10 | 9/10 | 7/10 | 7/10 |
| Neutral | 0/10 | 6/10 | 6/10 | 5/10 |
| Contradiction | 10/10 | 0/10 | 5/10 | 3/10 |
| Total tokens | 5551 | 6691 | 3901 | 3420 |
| Summed call latency ms | 61787 | 73940 | 47044 | 42646 |

Both new arms use 30 calls, 60 output tokens, zero abstentions.
Plain full vs plain pair: both correct 12, full-only 6, pair-only 3,
neither 9; nine differing predictions. Across all four formulations
only five rows are correct in every arm. Simpler full prompt reduces
token count versus prior original by 29.72%, but loses five correct
contradictions. Removing metadata and renaming fields saves further
tokens but loses three correct classifications. No quality-equivalent
cost saving claim. Client wall time 90.37s, client RSS not model peak.

The repeated sample is diagnostic, not prospective validation.
Training contamination and label artifacts remain unknown. Prompt
wording sensitivity is observed, not an isolated causal explanation.
No new model or architecture is qualified. A promising next control is
a dedicated three-class NLI encoder; exact public ONNX candidate pins
are recorded in #166 comment 7295547784. Compare class errors and resource
costs before considering adoption; do not treat scores as evidence truth.

Offline reproduction with pinned research environment:
python -B research/evidence-workspace/snli_framing.py verify < research/runs/20261201-snli-framing/receipt.jsonl
python -B research/runs/20261201-snli-framing/independent.py < research/runs/20261201-snli-framing/receipt.jsonl
