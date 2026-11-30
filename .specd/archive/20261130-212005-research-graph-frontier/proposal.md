# Proposal: research-graph-frontier

## Motivation

#160, following #158/#159. Reachable reference IDs do not prove complete coverage or preserve alternative edge identities.

## Current behaviour

The research graph probe compares reachable references on six frozen snapshots; it has no explicit frontier or large path-multiplicity control.

## Proposed solution

Compare native DuckDB bounded recursive traversal and independent breadth-first search on synthetic directed multigraphs. Retain all eligible internal edges and outgoing frontier edges. Compare compact closure with path enumeration on layered diamonds.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness only.
  - Depends on (added): none

## Impact

Research scripts, tests and reproducible observations only. No production graph dependency, inference, persistence or authority changes.

## Technical context

#160. Completeness is relative to supplied snapshot, scope and relation vocabulary, not truth or source completeness.

## Open questions

Whether native keyed recursion improves performance on representative workloads; no performance claim until measured.
