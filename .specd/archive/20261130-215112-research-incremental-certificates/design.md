# Design: research-incremental-certificates

## Non-goals

No production incremental cache, authority, real history, or model inference.

## Affected areas

- research/evidence-workspace/incremental.py: exact snapshot comparison, inverse dependency query, conditional certificates.
- research/evidence-workspace/test_incremental.py: independent completion oracle, transition and negative controls.
- research/evidence-workspace/incremental_probe.py: deterministic comparison and work accounting.
- research/evidence-workspace/incremental_timing.py: separate same-evaluator exploratory timing.
- research/evidence-workspace/test_incremental_archive.py: frozen archive verification.
- research/runs/20261130-incremental-certificates/: deterministic results.
- research/evidence-workspace/DUCKDB-NOTES.md: interpretation.
- .github/workflows/evidence-workspace-cpu.yml: offline archive path trigger only.

## Approach

Fixed bounded policy catalog with globally scoped premise IDs. Each policy maps its local A-Z symbols to premise identities. Input is a complete validated snapshot of already-bound states with exact source reference/digest pairs, policy identity and explicit coverage. Compare every supplied premise and policy against the prior snapshot, including additions/removals and reference-only changes. Compare DuckDB parameterized relational inverse dependency lookup over both old/new dependency maps against a thin in-memory dependency scan. Observed initial same-evaluator timing shows SQL connection/materialization overhead dominates this small workload. Preserve both routes and compare identical results; time counterbalanced repeated series separately from deterministic work counts. Recompute affected policies with analytical certificates from #162, retain unchanged results by value, drop deleted policies. If coverage incomplete, mark every policy unassessed and discard prior results; next complete snapshot rebuilds. Missing binding is unassessed, not U. State-bearing results retain all bound premise identities and all minimal certificates. Full independent rebuild uses exhaustive completions, no incremental cache. Exact result equality after every transition. Count evaluated policies and snapshot comparisons; record exploratory elapsed times separately, not as deterministic replay or general performance guarantees.

## Key decisions

Compare source digests as supplied by synthetic fixture; no real source authentication claim. Recompute every dependent policy even when current minimum witness does not use a changed premise. Full snapshot diff is not a trusted external change feed. No new service or extension.

## Trade-offs

Full snapshot scan and dependency construction overhead remain; no performance claim from counts. Bounded policies and authored states only.

## Spec impact

No-op deltas; preserve evidence provenance, coverage and bounded failures.

## Testing

Red/green, exhaustive finite independent oracle, deterministic seeded edits and exact archive replay; native SpecD and existing workspace QA.
