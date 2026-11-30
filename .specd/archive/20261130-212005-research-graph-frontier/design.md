# Design: research-graph-frontier

## Non-goals

No production graph service, policy inference, model SQL, new data access, or proof of entailment.

## Affected areas

- research/evidence-workspace/frontier.py: fixed scoped SQL closure and provenance-preserving edge projection.
- research/evidence-workspace/test_frontier.py: independent BFS, scope, cycle, diamond, parallel edge and cutoff tests.
- research/evidence-workspace/frontier_probe.py: reproducible path multiplicity control and aggregate result.
- research/evidence-workspace/DUCKDB-NOTES.md: interpretation and limitations.
- research/runs/20261130-graph-frontier/: compact deterministic result.

## Approach

Use an immutable supplied synthetic graph with bounded nodes, edges and depth. Filter scope and allowed relation types before traversing. Compute minimum distances by bounded recursive CTE with UNION, optionally compare USING KEY. Return every eligible edge between reached nodes plus outgoing edges to unreached nodes (frontier); retain identity and reference even for parallel contradictory edges. Completeness iff outgoing frontier empty, relative only to the scoped snapshot. Compare with independent Python BFS and edge partition; no truth/absence inference from truncated coverage.

Count path multiplicity on bounded layered DAGs with independent mathematical oracle. Contrast all-path enumeration with compact node/edge representation; distinguish structural counts from runtime or token savings.

## Key decisions

Prefer native SQL over new extensions for the bounded closure. No model calls, no arbitrary SQL, no private history. Fixed depth limit and deterministic output order.

## Trade-offs

No weighted graph or general proof calculus. Closure preserves reachability and edge identity, not all ordered paths or source validity. Graph size and depth bounds are research limits only.

## Spec impact

No-op deltas; preserve evidence provenance and bounded failures.

## Testing

Red/green real DuckDB and independent BFS; generated multigraph controls; replay result and existing native QA.
