# Proposal: research-decision-composition

## Motivation

#166: compare distinct cognitive operations without introducing additional model calls or production stages.

## Current behaviour

Existing archives contain matched relation and sufficiency judgments, but no composition analysis.

## Proposed solution

Evaluate fixed candidate-only compositions, measure abstention and wrong decisive outcomes separately.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Offline analysis only, no authority or runtime change.

## Technical context

#172, #174, #176, #177, #178; exact archived model outputs.

## Open questions

Complementarity, common errors and useful coverage lost by gating.
