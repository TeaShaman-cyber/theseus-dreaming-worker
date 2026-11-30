# Cognitive relation specialization (#166)

Frozen source 686b64a7a69f844607b431bf1661c7a784185a78,
fixture SHA256 2f28f4673518e54095812293791553c6d278914d4327dea355f10d6490a2b2da.
GitHub Actions 46530371019 attempt 1: verify and CPU both SUCCESS.
Artifact 15431836636 (11251 bytes), ZIP SHA256
e415b7c41c40c51a81628e4476b413c1319b568445b9f06193575570867c5f67,
verified independently; all ten original payload hashes matched.
The shared workflow's deterministic.json and simulated.json are prior
typed workspace controls, not new semantic model measurements.

Same pinned Phi-4 Mini Q4_K_M and llama.cpp b12849, hosted public CPU,
4 threads, seed 7, no prompt reuse or context shift. Twelve authored English
claim/evidence pairs, four each support/contradiction/neutral. Each pair
presented to three independent calls in rotated order, same evidence,
different question and response alphabet. Unified S/C/N/X, binary Y/N/X.
Split composition treats dual yes or abstention as unresolved, never neutral.
Gold absent from requests. All 36 calls returned valid transport/accounting
and stopped with two completion tokens each. No paid inference API,
private history, production stage or retained weights.

| Measure | Unified | Two binary queries |
|---|---:|---:|
| Correct relation | 8/12 | 4/12 |
| Correct contradiction | 4/4 | 2/4 |
| Neutral incorrectly nonneutral | 4/4 | 1/4 |
| Unresolved | 0 | 7 |
| Conflicts (dual yes) | 0 | 7 |
| Calls | 12 | 24 |
| Prompt tokens | 1626 | 3348 |
| Output tokens | 24 | 48 |
| Total tokens | 1650 | 3396 |
| Summed call latency ms | 21882 | 43569 |

Unified correctly classified every support/contradiction case but none of
the neutral cases. Split missed all four support cases (dual yes), resolved
two contradictions and two neutral cases correctly, and left seven cases
unresolved. Both correct 2/12, unified only 6/12, split only 2/12, neither
2/12. Separate binary accuracies: support 8/12, contradiction 7/12;
always-no achieves 8/12 for each due to label prevalence, and always-neutral
relation baseline gives 4/12. The preregistered exact text/scope baseline
covers 2/12 correctly and abstains on ten. It is intentionally limited,
not a proof those ten require an LLM.

Exploratory post-hoc check, not an additional observed run: overwrite
unified results using the explicit scope-mismatch and reported-role
exclusions and exact-text independent match. Three cases are determined
by these rules, and the remaining nine use the already observed unified
predictions. This gives 10/12 on these same authored cases; two neutral
cases (unchecked digest and hypothetical coverage) still fail. No
prospective accuracy, token/cost or latency saving claim from this check.

Original receipt and summary are preserved. Primary offline verifier
reconstructs all 36 request hashes and exact scores; independent.py uses
separately written gold and composition/scoring over raw rows, reproduces
both arm totals and paired discordance, and reports per-class confusion
and binary accuracy in audit.json. The latter is a derived audit, not a
runner payload. Client wall time 65.89s; client RSS is not model peak RSS.

Disposition: no benefit from this specific binary decomposition. Keep the
relation judgment intact as a candidate task; use deterministic scope/role
gates where sufficient and evaluate neutral/insufficient-evidence handling
on new held-out cases. Different response alphabets and instructions are
confounded; this comparison does not isolate a causal mechanism or establish
general small-model capability. No claim of independently human-labeled data.

Reproduce without model calls using the pinned research environment:
python -B research/evidence-workspace/relation_specialization.py verify < research/runs/20261201-relation-specialization/receipt.jsonl
python -B research/runs/20261201-relation-specialization/independent.py < research/runs/20261201-relation-specialization/receipt.jsonl
