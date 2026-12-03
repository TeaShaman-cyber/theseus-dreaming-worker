# Design: research-public-refresh-utility

## Non-goals

No production gate, source deletion, memory write, private egress, new paid inference, independent-perspective contract change, or threshold tuning.

## Affected areas

- `research/evidence-workspace/public_refresh_utility.py` — downstream local CPU candidate analysis, replay and accounting.
- `research/evidence-workspace/test_public_refresh_utility.py` — format, source identity, frozen protocol, routing and cost controls.
- `.github/workflows/tdecision-advisory-cpu.yml` — reuse pinned Phi-4 runtime with explicit separate opt-in.
- `research/runs/20261203-public-refresh-utility/rubric.json` — frozen case-specific content criteria.
- `research/runs/20261203-public-refresh-utility/` — receipts, qualitative scoring and reproducible comparison.

## Approach

Reuse the eleven residual pairs from #190, three exact replays bypass all inference. One pinned Phi-4-mini Q4_K_M generative analysis per residual, same primary evidence and focus as the router, no gold, decision probabilities or routing labels in model state. Ask for a concise scoped update, retention or deferral with a substantive natural-language claim. A simple line protocol constrains serialization only: action | claim | PI, with P and I deterministically resolved to exact prior/incoming evidence records. Both source references are retained for audit; this does not prove semantic support. Candidate only, not a production proposal or admission. Output bound 192 tokens; preflight requires prompt plus output to fit existing 8192 physical context. One attempt per residual; preserve raw response, truncation/invalid and journal. Author freezes required facts and prohibited overclaims before inference; post-run content judgment by the researcher against the rubric is explicitly not independent human gold. Replay exact-only, Clef, Flash, T-Decision and Hindsight routes on the actual frozen outputs. Count retained/lost correct useful updates, incorrect proposals and correctly retained knowledge separately; do not count a skipped item as an observed successful generation. Compare measured downstream work saved and added decision-stage calls, input/output tokens and summed latency, with token counts across different tokenizers not equal compute and latency counterfactual, not measured wall time. No pricing claim absent billing evidence. Source text, hashes, model/runtime pins, exact request identities and original outputs preserved.

## Key decisions

One generative baseline, no council. Freeze rubric before observing outputs. A missed material update remains a routing failure even if this generator would also fail to recover it. No model adoption from this cohort.

## Trade-offs

Tiny reused author-labeled cohort, one generator, historical distinct execution hosts. Cost arithmetic is additive replay, not live end-to-end execution. No inference about general Dreaming Worker quality.

## Spec impact

No-op deltas.

## Testing

Red/green parsing and invalid outputs, prompt identity and no gold, exact source and route identity, cost accounting and replay.

## Revised prompt control

Protocol v1 completed all eleven calls but yielded no fully useful artifact against the frozen rubric, including six literal placeholder copies and three length stops. Preserve v1. V2 changes only the system prompt, removing literal serialization examples and requesting one or two short substantive sentences; same user-state bytes, grammar, physical context, output budget, model/runtime, rubric and routing receipts. This is post-outcome repair on a reused diagnostic, not independent validation.
