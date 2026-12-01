# Cloudflare Clef sufficiency diagnostic (#166)

Frozen execution source 5edecf20315ba31612f5cd2d85a42c3cab0e9c8c.
72/72 REST responses, exact offline replay and independent score.
Model selectors @cf/cloudflare/clef-flash and @cf/cloudflare/clef
via the existing exe.dev credential-injecting Cloudflare proxy.
Hosted model revision UNKNOWN; not a pinned local weight run.
No credentials retrieved, new token, new subscription, gateway,
production deployment, private history or new authority.

## Method

The exact 36 bilingual authored examples and joint question/state
from #174 were reused, changing only the model selector. Flash first,
then Clef, serial requests, no retries or threshold tuning.
One call per case with relation Choice and upstream-style sufficiency
Score. Candidate S/C only if unique top sufficiency level is full
and unique top relation is decisive; otherwise DEFER.
Provider confidence/expected score are retained but are not used in
policy or treated as portable calibrated probabilities. Raw response
envelopes, request hashes, latency and usage preserved.
Gold not sent. Reused sample is diagnostic, not prospective validation.
Historical Hindsight ran on a different CPU/runtime, not a controlled
hardware speed comparison. Model families are not independent votes.

| Measure | Hindsight joint (historical) | Clef-flash | Clef |
|---|---:|---:|---:|
| Raw relation correct | 26/36 | 28/36 | 31/36 |
| Sufficiency correct | 30/36 | 33/36 | 32/36 |
| Correct decisive candidate | 21 | 24 | 24 |
| False decisive candidate | 5 | 3 | 4 |
| Neutral deferred | 8/12 | 9/12 | 8/12 |
| Decisive deferred | 2/24 | 0/24 | 0/24 |
| Correct contradiction relation | 11/12 | 12/12 | 12/12 |
| Input tokens | 7911 | 12051 | 12051 |
| Calls | 36 | 36 | 36 |
| Summed call latency (s) | 79.3473 | 5.2235 | 11.0121 |

Flash English all 18 final policy outcomes correct; Russian 15/18
(three neutral examples false decisive: time, all, revision).
Clef English 16/18 and Russian 16/18; four false decisive examples,
all neutral (all/revision, both languages). These outcomes are not
evidence of reliable generalization. Clef's higher raw relation
accuracy does not imply safer stopping decisions. Hindsight's
21 correct decisive plus 8 neutral deferred are 29/36 correct
policy outcomes; Flash 33/36, Clef 32/36.
DEFER is not a semantic proof of neutrality.

Observed REST median 136.950ms Flash and 232.205ms Clef,
max 232.297ms and 975.210ms respectively; sequential same VM/proxy,
not randomized model order, no controlled warm/cache comparison.
No provider compute-only timing inferred.

## Cost and quota

Official Workers AI prices observed 2026-12-01:
https://developers.cloudflare.com/workers-ai/models/clef-flash/
https://developers.cloudflare.com/workers-ai/models/clef/
https://developers.cloudflare.com/workers-ai/platform/pricing/
Flash USD 0.038/M input, Clef USD 0.24/M input; no output charge.
12051 tokens each, 24102 total, 0 output tokens. Nominal undiscounted
cost USD 0.003350178 (roughly 305 Neurons at USD 0.011/1000).
Free daily allocation 10000 Neurons. Account subscription list was
empty and the same-day GraphQL analytics returned zero rows before
and after; this does not verify actual billing or instant quota
consumption (analytics can lag or omit the route). Conservative
preflight and input cap used, no paid overage intended.
No final invoice or hard real-time free-balance guarantee.
No account identifiers in archive.

## Disposition

Both hosted models improve this reused diagnostic; neither
qualifies for autonomous semantic decisions. Flash is an attractive
candidate for a matched held-out textual comparison, not adopted.
Do not add a council or a new inference stage yet. Preserve
separate semantic relation, sufficiency, and deterministic policy.
Next: external human-labeled textual inference cases with a frozen
selection, no gold egress, same questions and independent scoring.
Cloudflare AI Gateway may later instrument controlled experiments;
direct REST already suffices and avoids deploying a new service.

Offline replay:
python -B research/evidence-workspace/clef_sufficiency.py verify < research/runs/20261201-clef-sufficiency/receipt.jsonl
python -B research/runs/20261201-clef-sufficiency/independent.py < research/runs/20261201-clef-sufficiency/receipt.jsonl
