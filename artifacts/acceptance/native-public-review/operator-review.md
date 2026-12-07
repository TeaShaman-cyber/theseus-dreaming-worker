# Operator review — #211

**Disposition: PARTIAL; use verified source observations, not the model proposals as accepted knowledge.**

This is a manual review of actual public historical engineering records using the existing Pilot2 worker, not a new text benchmark. It is not a live Session Search refresh or a production admission. The operator report below is authored from the verified evidence, with model contribution explicitly separated.

## What can be retained

- [R04 and C15 scoped observations](https://github.com/TeaShaman-cyber/theseus-dreaming-worker/blob/46d54eb49f28e4ff1989323e7a806f917a2b615e/research/runs/20261204-native-observation-packet/packet.json): both declared artifact bundles have unchanged bound content across the recorded revisions. Their merge observations are separate material lifecycle evidence. Retain the content identity only within the verified declared members; review the merge observations without reasserting scientific validity or treating the whole event as duplicate.
- The same packet, observations 4 and 5: Birch v5 recorded two validated passes, nine derived-only stored proposals and a stored completion. Birch v6 recorded one validated pass, one known failure, three validated-but-uncommitted proposals and no durable completion. These are distinct work identities, not a demonstrated temporal regression or controlled before/after pair. Neither observation establishes checkpoint advancement.
- [Exact property receipts](https://github.com/TeaShaman-cyber/theseus-dreaming-worker/blob/b61d80d072a4cfc55ebe1fd85edbdd7778eb7785/research/runs/20261204-native-property-lookup/report.json): Birch v6 journal ordinal 4 contains OUTPUT_BUDGET_EXHAUSTED; the R04 result.json SHA256 is distinct from its bundle fingerprint. No LLM is necessary to recover these properties.

## Actual model result and review

Gemma 4 31B free: HTTP 429, no usable result, provider generation/debit unknown. Nemotron 3.5 Lightning free: HTTP 200, normal reported finish, four schema-valid proposals, exact source references validated. Two attempted passes, one valid, zero canonical writes. The existing worker correctly returns PARTIAL; no successful two-family result or checkpoint is asserted. Provider-reported 6,490 input / 12,527 completion (11,482 reasoning) / 19,017 total tokens; 78.434 s provider latency and 78.69 s process elapsed. No measured expanded-input comparison in this run. Raw SSE was not retained by this runner; the original process result remains in private VM custody. Catalog pricing zero, actual debit unknown.

Author review against exact archived evidence, not an independent adjudication:

| Proposal | Assessment | Reason |
|---|---|---|
| R04 SAME_BOUND_CONTENT | Supported, redundant | Directly available in observation 0; no new model-derived knowledge. |
| Birch v6 budget exhaustion prevented full validation | Qualified inference | Observation 5 supports the incomplete execution; exact failure code requires receipt 0. No causal mechanism beyond recorded failure is established. |
| Output exhaustion causes VALIDATED_NOT_COMMITTED | Unestablished generalization | Receipt 0 establishes a failure code, not a universal causal rule. Disposition is in observation 5, which the proposal did not cite. Timeout and infinite-loop explanations are speculative; suggested falsifier does not isolate a causal mechanism. |
| Birch v5 durable completion status unknown | Contradicted for recorded historical completion | Observation 4 explicitly reports completionStored true. Independent source authenticity/currentness remains limited, but that is different from the recorded completion status. |

The model omitted the C15 and lifecycle observations. Valid source references and valid JSON are not sufficient for semantic acceptance. No novel actionable finding beyond the deterministic source observations is established by this pass.

## Concrete next operational check

Use the existing durable worker and its journal receipts on an explicitly permitted new public record, not another grammar fixture. Before independent analysis, retain known exact content identities and attach lifecycle changes separately. After inference, compare claimed execution/lifecycle facts against the same typed receipts; preserve unsupported claims as candidates. Check that the actual durable completion/commit state is never inferred from validated proposals or the model's wording. A successful new public work item should have a source-linked operator report with both independent perspectives or explicit partial status, and a replay that does not make additional model calls. No automatic canonical memory write, no new paid dependency, no automatic skip of independent discovery.
