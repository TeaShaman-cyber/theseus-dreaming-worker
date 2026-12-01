# Proposal: research-hindsight-sufficiency

## Motivation

#166: Hindsight classified 10/12 neutral engineering examples as decisive.
Its current upstream Reflect uses a separate three-level sufficiency Score.

## Current behaviour

One relation choice per request, no separate sufficiency measurement.

## Proposed solution

Compare the upstream-style Score and relation choice separately versus
jointly in one forward pass on the same frozen bilingual fixture.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Bounded CPU experiment and original receipts only.

## Technical context

#166, #173; upstream main 2b59d116d3905182fe575d5ec9aaa2fbf216a520,
decision_model.py:588-632 and issues #6555, #4567.

## Open questions

Sufficiency discrimination, batching effects, selective risk and transfer.
