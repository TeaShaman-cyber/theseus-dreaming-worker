# Insufficiency-first relation classification (#166)

Frozen source 0ebca75ca1e26a8c07af28f2beb029e7fdbc188a,
fixture SHA256 0599271f54720040b995087a5c17dad95c85179ebb8943418b050b48e39a9da2.
GitHub Actions 46535465341 attempt 1: verify and CPU both SUCCESS.
Artifact 15434500563 (9828 bytes), ZIP SHA256
f6182759ea8bd1375980763ed828c480233040f070567dfad3d8bd3a686f6d96,
verified independently; all ten original payload hashes matched.
Shared workflow deterministic.json and simulated.json are prior typed
workspace controls, not new semantic model measurements.

Twelve new authored English pairs, 3 support/3 contradiction/6 neutral,
frozen before inference. Same Phi-4 Mini Q4_K_M and llama.cpp b12849,
hosted CPU, seed 7, four threads, no context shifting or prompt reuse,
same SCNX output grammar. Original unified prompt on all 12 pairs versus
an insufficiency-first prompt on 10 eligible pairs. Two other pairs
receive neutral deterministically because their explicit metadata
indicates either a different scope or a reported rather than independent
observation. This is eligibility under the experiment's supplied rule,
not verification of actual source authority. The model sees the same
packet in each matched pair, never gold or another model's answer.
Alternate order; no retries, no paid inference API or private history.
All 22 calls returned valid transport/accounting and stopped with two
completion tokens including stop. X is valid abstention, not neutral.

| Measure | Original | Guarded insufficiency-first |
|---|---:|---:|
| Correct relation | 6/12 | 11/12 |
| Correct contradiction | 3/3 | 3/3 |
| Neutral incorrectly nonneutral | 5/6 | 1/6 |
| Unresolved | 1 | 0 |
| Calls | 12 | 10 |
| Prompt tokens | 1605 | 1724 |
| Output tokens | 24 | 20 |
| Total tokens | 1629 | 1744 |
| Summed call latency ms | 20605 | 20189 |
| Matched residual correct | 6/10 | 9/10 |

On the ten residual pairs, both correct six, guarded only three,
original only zero, neither one. The new prompt corrects incomplete
check, conditional approval and ambiguous measurement; it still mistakes
a listed but unread backup for established readability. The two
metadata-gated cases account for the remaining two improvements.
Always-neutral baseline 6/12; deterministic eligibility gate alone
covers two of twelve and abstains on ten. The original model's abstention
does not count as a correct neutral classification.

The guarded arm uses two fewer model calls but 115 more total tokens
(+7.06%) because of the longer prompt. Summed call time is similar;
no statistically established latency improvement or quality-equivalent
cost saving. This is a tiny prospective authored fixture, not an
independent human-labeled dataset, general model ranking or evidence of
performance on real conversations. The matched residual comparison
changes the prompt while holding model, evidence and output alphabet
fixed. Overall comparison combines gate and prompt effects. No claim
that instruction order alone caused the improvement.

Original bytes preserved. Primary verifier reconstructs all 22 request
hashes and the complete summary. Independent scoring over raw attempts
reproduces all arm totals and matched outcomes; audit.json includes
per-class confusion. Independent audit is derived, not a runner payload.
Client wall time 41.13 s; RSS measures client, not model peak.

Disposition: retain insufficiency-first prompt and explicit eligibility
gate as research candidates, not a production stage. A relation output
remains advisory; neither matching grammar nor a model's correct
classification authenticates evidence. Next compare against independently
labeled examples with unrelated language and tasks, rather than keep
tuning on these authored pairs.

Offline reproduction with pinned research environment:
python -B research/evidence-workspace/insufficient.py verify < research/runs/20261201-insufficient-evidence/receipt.jsonl
python -B research/runs/20261201-insufficient-evidence/independent.py < research/runs/20261201-insufficient-evidence/receipt.jsonl
