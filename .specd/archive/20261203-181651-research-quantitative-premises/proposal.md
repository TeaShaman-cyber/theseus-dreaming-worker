# Proposal: research-quantitative-premises

## Motivation

#184 follows #97/#158/#160/#166. T-Decision A and B2 repeatedly classify an interval crossing a numeric threshold as sufficient. Test the exact typed operation, not a new text classifier.

## Current behaviour

Evidence workspace supports typed eligibility, coverage and T/F/U policy; numeric intervals are not separately evaluated.

## Proposed solution

Use standard-library rational arithmetic and a bounded closed-interval predicate. Compare against independent rational witness partition and naive midpoint/endpoint controls. Preserve exact counterexample references.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Research-only files and replayable results. No production, provider, authority, storage, external inference or new dependencies.

## Technical context

#184, #97, #166 and merged #180–183. A uses <50ms; B2 uses <=50ms. Bound typed inputs manually. No natural language binding claim.

## Open questions

Which failures are exact arithmetic rather than semantic binding? Can abstention and scope reasons remain explicit without a new engine?
