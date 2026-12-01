# Hindsight sufficiency and multi-question diagnostic (#166)

Frozen source 6aa12f4fd0ead28c099c2307afe69b23d5967872.
GitHub Actions 46569034789 attempt 1 SUCCESS, artifact 15448674048,
ZIP SHA256 f7f996b17a2f2dffcbd40148bfe6fff2fff453d22b659e097fa85b0074caa10e.
108/108 calls complete, exact offline replay and independent audit agree.
Original eight artifact files preserved; independent.py and audit.json
are derived locally. Model-file manifest and runtime version list
byte-identical to the previous Hindsight run, not a fully hash-locked
transitive environment. No private history, paid API, new service,
production dependency or authority change.

## Upstream evidence

Read-only vectorize-io/hindsight main
2b59d116d3905182fe575d5ec9aaa2fbf216a520.
hindsight-api-slim/hindsight_api/engine/decision_model.py:
277, 522–528, 588–632: ordered none/part/full Score, top full
ends retrieval; head truncation still present.
reflect/agent.py:1155–1187, 1287–1319, 1536–1575, 1639–1676:
technical failure fallback and bounded forced recall before some
absence claims. These do not prove semantic sufficiency accuracy.

- https://github.com/vectorize-io/hindsight/issues/6555 (OPEN)
  reports repeated retrieval, head truncation and identical inputs.
- https://github.com/vectorize-io/hindsight/issues/4567 (CLOSED)
  reports false absence from summaries; maintainer confirmed the
  coverage problem, prompt steering had limited effect.
- https://github.com/vectorize-io/hindsight/pull/5621 historical
  development model 49/56, Jev 57/57, corrected belief retained once.
  Not the current checkpoint.
- https://github.com/vectorize-io/hindsight/pull/5801 (OPEN)
  proposed explicit abstain. No claim of merge or deployment.
- https://github.com/kyr0/typed-decision-bench at
  1ef8b4602b8c74025c709b1d99cdd61b3d270fe6:
  evidence_sufficiency, stopping_decision_sufficiency,
  calibration_under_ambiguity each 80 test / 20 calibrate examples.
  First two include numeric threshold comparisons that ordinary
  code can decide. Not equivalent to textual NLI.
- https://github.com/clduab11/jev-test/blob/main/docs/JUDGMENT_SPEC.md
  describes separate sufficiency and conflict judgments, bounded
  refinement and abstention. Related design, not verified accuracy.

No exact report of our bilingual neutral-class error was found;
private Slack not inspected. No upstream mutations.

## Protocol

Same 36 authored EN/RU cases, same Hindsight 1127 checkpoint
75ac8fbc27d29b4a10a0dedc84ccfce9e71cc7f7, official CPU
Transformers backend, float32, four threads. For each case, three
rotated arms with identical text state: relation only, upstream-style
sufficiency only, and both questions in one pass. Relation choice
uses prior criteria; sufficiency asks whether the evidence answers
the question without guessing, with three ordered levels.
State reformatted relative to the prior JSON baseline; fresh
separate vs joint comparison controls the state and questions.
Argmax full plus decisive relation permits a candidate S/C;
otherwise DEFER. Ties defer. DEFER is not a proven neutral truth.
No threshold tuning, retries, or output generation.
Gold not sent. Reused diagnostic, not prospective validation.
Partial vs none not independently annotated; only full vs not-full
is scored. Joint questions are not independent models.

## Results

| Measure | Separate | Joint |
|---|---:|---:|
| Relation correct | 25/36 | 26/36 |
| Neutral relation correct | 2/12 | 3/12 |
| Contradiction relation correct | 11/12 | 11/12 |
| Sufficiency correct | 28/36 | 30/36 |
| Neutral incorrectly full | 3/12 | 4/12 |
| Correct decisive candidate | 18 | 21 |
| False decisive candidate (all classes) | 4 | 5 |
| Neutral deferred | 9/12 | 8/12 |
| Decisive deferred | 5/24 | 2/24 |
| Calls | 72 | 36 |
| Input tokens | 9738 | 7911 |
| Sum request latency s | 105.5494 | 79.3473 |

Relative to separate calls, joint reduces input tokens 18.76% and
summed latency 24.83% on this runner. Candidate coverage 22/36 vs
26/36, false decisive counts 4 vs 5; no established quality-equivalent
cost saving or calibrated risk bound. Relation matches 35/36,
sufficiency level 31/36, final policy 32/36. EN correct decisive
9 vs 11, false 1 vs 1, neutral deferred 5 vs 5; RU correct decisive
9 vs 10, false 3 vs 4, neutral deferred 4 vs 3.
No independent model agreement or generalization claim.

Prior JSON relation-only receipt: 25/36, 10/12 neutral false
decisive; four of those ten had top probability >0.9. Gate reduces
unsupported candidates, not necessarily incorrect semantic relation
predictions. Probability is not calibrated truth. No threshold
selection using these 36 cases. Historical baseline used different
CPU, so no direct speed ratio.

Hosted AMD EPYC 7763, 4 CPU, wall 3m11.39s for all 108 calls,
init 3.340s, peak RSS 4868208 KiB. Zero generated output tokens.

## Disposition

Promising mechanism for conservative candidate deferral, not an
authority. Joint pass trades slightly more false decisive candidates
for coverage and fewer calls. Neither policy is qualified for
autonomous use. Preserve raw relation, sufficiency level and
defer status separately; require changed evidence before repeated
sufficiency evaluation, distinguish incomplete coverage from absence.
External held-out textual sufficiency examples and matched
calibration are still needed.

Offline reproduction:
python -B research/evidence-workspace/hindsight_sufficiency.py verify < research/runs/20261201-hindsight-sufficiency/receipt.jsonl
python -B research/runs/20261201-hindsight-sufficiency/independent.py < research/runs/20261201-hindsight-sufficiency/receipt.jsonl
