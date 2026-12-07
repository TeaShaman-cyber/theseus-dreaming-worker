# Proposal: matched archive versus packet

## Motivation

#204 prepares six scoped observations. Test actual downstream context
use, not just archive byte reduction.

## Current behaviour

The compact packet omits source details by design.

## Proposed solution

Compare the same twelve factual questions and model with compact and
expanded historical archives, counting both retained facts and abstentions.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Public-only research. No production or memory admission.

## Technical context

#190/#204; existing Particle free-route and transport controls.

## Open questions

Does the packet preserve shared facts and identify missing detail safely?
