# Real CI event review — #211

**Outcome: practical fix verified by existing CI; model analysis PARTIAL, no canonical knowledge writes.**

## Facts established without inference

The PR212 quality-report job failed because two tests attempted to read historical Git objects that were unavailable in that checkout. Its checkout step did not request full history, while the separate QA job did. The reviewer comment dismissed the concern based on the latter workflow. The exact error and reviewer excerpt are preserved as distinct observations, not conflated with accepted facts. A depth-one clone reproduced both failures. The correction at `13ba04ae59753783d643a25ba80120e08bf1e127` verifies the checked-in archive bytes against pinned SHA-256 digests and keeps the original request byte-identical. Both shallow-clone tests and all 593 local JS tests passed. The existing corrected-head [quality-report job](https://github.com/TeaShaman-cyber/theseus-dreaming-worker/actions/runs/47431684007/job/145386307735) also completed successfully; its checkout and combined coverage steps passed. This does not establish PR merge acceptance.

## Residual semantic analysis

Five source excerpts and already-established observations were frozen before invocation. Inspired by arXiv:2611.09807, the task requested an atomic interpretation with a short verbatim anchor and one falsifiable additional check, not a new factual summary. Source excerpts include full-source digests and offsets; the mutable review comment and expiring log are observed snapshots, not immutable Git blobs. The source bytes of those two records were not archived in full. Model proposal references and the exact reviewer quote were checked against the frozen input.

| Route | Result | Reported input | Reported output | Reasoning |
|---|---|---:|---:|---:|
| Ernie 5.5 Flash free | Two proposals, normal finish | 2554 | 4949 | 3884 |
| Nemotron 3.5 Lightning free | Budget exhausted before usable final text | 3233 | 8192 | 8192 |

44.86 seconds process elapsed, two attempted passes, one valid, 18,928 total reported tokens across both calls, no retry and no canonical writes. Catalog price zero at preflight, actual debit unknown. The 8192 output ceiling was chosen for this bounded pilot, not a provider limit. No matched cost comparison with the earlier native archive run is justified because the tasks, evidence and models differ. No durable two-perspective completion is asserted.

### Operator assessment

1. Ernie accurately quotes the reviewer assumption and distinguishes the two checkout configurations. The useful interpretation is narrower than its wording: the reviewer inspected one workflow, and the conclusion did not cover another. Calling the quality-report path non-canonical is not supported. The conclusion was already available from the deterministic diagnosis, not newly discovered by the model.
2. The suggested shallow CI job is a concrete check, but existing quality-report already exercises the shallow path and the corrected-head result is green. No additional job is needed. A parity lint across workflows would reject potentially intentional differences; inspect history-dependent operations against each actual execution surface instead. The claim that the fix was already merged is unsupported (PR212 is still open). The proposed falsifier would establish a local check, not a general causal guarantee against future failures.

## Action and disposition

Keep the fixed read-only preparation tool in PR212. Reuse existing quality-report as the shallow-checkout verification rather than add a duplicate workflow or universal parity policy. For reviews spanning shared tooling, identify each execution surface before dismissing a configuration-dependent concern. Preserve source observation and reviewer inference separately. The actual work was completed without model-driven changes; the model suggested a check which was discharged using existing CI. No new runtime or external model dependency, no autonomous source ingestion, no new ledger completion. The next application should use a genuinely unresolved semantic engineering question rather than ask models to re-derive this repaired defect.
