# Design: research-quantitative-premises

## Non-goals

No automatic text extraction, production changes, new database, model calls, policy authority, or generalized symbolic solver.

## Affected areas

- `research/evidence-workspace/quantitative.py` — exact predicate and scoped evaluation.
- `research/evidence-workspace/test_quantitative.py` — authored and exhaustive controls.
- `research/runs/20261203-quantitative-premises/fixture.json` — frozen typed cases and source pins.
- `research/runs/20261203-quantitative-premises/result.json` — deterministic replay.
- `research/runs/20261203-quantitative-premises/README.md` — limitations and result.
- `research/runs/20261203-quantitative-premises/SHA256SUMS` — archive integrity.

## Approach

Finite closed rational intervals, decimal strings only (bounded length, no float coercion), explicit s/ms/us scales, operators < <= > >= == !=. All possible points satisfy -> T; none satisfy -> F; mixed -> U. Independent oracle partitions interval at threshold and checks endpoints and interior witnesses. Invalid/empty bounds rejected; no vacuous truth. Observation identity, exact subject/revision/metric/measurement, receipt role and integer observation time within inclusive allowed window are required; missing/mismatched fields excluded with explicit reasons. Time bounds are pre-bound integer ticks, not parsing dates. Coverage PARTIAL/STALE -> unassessed (null), even if eligible evidence seems conclusive. COMPLETE with no eligible evidence -> U; disjoint eligible intervals describing the same measurement -> conflict U even if same directional verdict; overlap not intersected to strengthen a result; aggregate only unanimous T/F, otherwise U. Preserve all eligible IDs and excluded reasons. Bounds: at most 64 observations, finite decimal <=32 characters, nonempty scope strings <=128. No claim that these policies establish source truth.

Freeze A/B2 typed counterexamples and new controls before implementation. Exact source SHA256, distinct strict/non-strict comparisons, source scope assignment explicitly manual. Compare naive low/high/midpoint predicates only on single eligible interval cases. Exhaustive finite grid of endpoints/thresholds and all six operators; unit invariance under exact scaling. Independent point witnesses, plus manually labeled scope and conflict cases. Report archived semantic sufficiency failures separately, not accuracy comparison with oracle-bound input.

## Key decisions

Closed intervals only; strictness belongs to comparison operator. Overlap is deliberately not fused. Unknown and unassessed are distinct. Invalid input is rejected rather than producing a verdict.

## Trade-offs

No general interval algebra or language binding; scope/coverage must already be reliable. Synthetic gold and discrete witness partitions test this finite predicate family, not real-world source reliability.

## Spec impact

No-op deltas.

## Testing

RED/GREEN authored controls, independent exhaustive oracle, metamorphic unit invariance, malformed input, scope and coverage, archive replay.
