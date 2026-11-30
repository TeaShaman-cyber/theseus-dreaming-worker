# SNLI external annotation transfer (#166)

Frozen source d56ae49472dfbe62bd1f12bb103755ccb02f9618.
Run 46537829440 attempt 1, both jobs SUCCESS. Artifact 15434598442,
ZIP SHA256 06de57c1e4e6c8c0b3d7a38180722d705877e66d4fe3e9354ca343d235e7498c.
All ten original payload hashes verified. Exact request/summary replay and
separately written label-based scoring agree. Shared workflow deterministic
and simulated JSON are earlier typed controls, not this model measurement.

Public Stanford SNLI test split at cdb5c3d5eed6ead6e5a341c8e56e669bb666725b;
Parquet SHA256 4696deda851c4d2385f26b58f2e13f9ed9f08ea7b42a3f4c2b97a9d08448878c.
30 rows selected by preregistered hash ranking, 10 per label, excluding
only unlabeled rows. Exact original labels/texts and separate CC BY-SA 4.0
attribution in research/evidence-workspace/snli/. Python and SQL selection
agreed. Sample hash 33719dab7922855345fa90526441c1828358ce692f1d3fcd1e1a54d02857a1a2.
Mapped fixture ac667ddba34df8d472c8cc99ec9523241e8b5ad98641ab5450db01a9708c46b1.

Same pinned Phi4 Q4_K_M/llama.cpp CPU, same evidence/grammar SCNX,
identical common framing that assumes the premise true for textual inference.
Original and insufficiency-first prompts differ only by their prior
instruction text. No scope/role exclusions: those fields are synthetic.
All 60 calls completed with valid transport, accounting and output. No
paid inference, real history, production stage or retained weights.

| Measure | Original | Insufficiency-first |
|---|---:|---:|
| Correct | 17/30 | 15/30 |
| Entailment correct | 7/10 | 9/10 |
| Neutral correct | 0/10 | 6/10 |
| Contradiction correct | 10/10 | 0/10 |
| Neutral false nonneutral | 10/10 | 4/10 |
| Unresolved | 0 | 0 |
| Calls | 30 | 30 |
| Prompt tokens | 5491 | 6631 |
| Output tokens | 60 | 60 |
| Total tokens | 5551 | 6691 |
| Summed call latency ms | 61787 | 73940 |

Paired: both correct 7, original-only 10, guarded-only 8, neither 5.
The new prompt improves neutral recognition but classifies all ten
contradictions as neutral. Do not adopt it based on the earlier authored
11/12 result. Total tokens increase 20.54%; no quality-equivalent saving.
Always-one-class accuracy is 10/30 by balanced sampling. Client wall time
136.35 s; client RSS is not model peak.

This small balanced sample does not estimate overall corpus performance.
SNLI is a public benchmark, possible training contamination unknown,
and textual inference does not authenticate evidence or establish actual
source authority. The experiment cannot isolate the cause of the shift
from the instruction text. Labels are independent of project authorship,
not necessarily free from annotation artifacts. No model selection or
deployment decision. Next consider explicit class-balanced controls and
calibration, without tuning on these 30 examples. Maintain separate
insufficiency and contradiction acceptance criteria.

Offline reproduction:
python -B research/evidence-workspace/snli_transfer.py verify < research/runs/20261201-snli-transfer/receipt.jsonl
python -B research/runs/20261201-snli-transfer/independent.py < research/runs/20261201-snli-transfer/receipt.jsonl
