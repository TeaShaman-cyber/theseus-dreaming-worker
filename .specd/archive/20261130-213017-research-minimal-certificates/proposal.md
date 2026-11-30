# Proposal: research-minimal-certificates

## Motivation

#97 and #161: compact graph closure preserves edges but does not identify minimum evidence sufficient for one decision.

## Current behaviour

Existing minimax planner selects queries until all completions agree; graph closure preserves all reachable evidence.

## Proposed solution

Compare all inclusion-minimal decision certificates and minimum-cardinality certificates under fixed three-valued DNF, using SQL completion groups and independent analytical DNF formulas. Measure six frozen states, sensitivity and reuse limitations.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Research scripts, tests and result only; no runtime or authority change.

## Technical context

#97 comment 7292484676. Four synthetic policies, six snapshots. Unknown is distinct from unassessed. A certificate proves a current conditional decision, not a complete assessment or source truth.

## Open questions

Transfer to independently verified real policies remains untested.
