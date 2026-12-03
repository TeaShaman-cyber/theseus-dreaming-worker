# Proposal: research-public-knowledge-refresh

## Motivation

#134 produced actual derived knowledge about Session Search; #166 showed that adding a decision advisory to every generative pass did not improve outcomes. #190 tests whether semantic reuse can avoid unnecessary repeated analysis of a selected knowledge item.

## Current behaviour

Exact work replay already avoids inference; semantic refresh remains unresolved.

## Proposed solution

Use actual public project records and one prior public analysis archive, freeze scoped reanalysis labels, compare exact reuse and two pinned small decision models, then measure downstream useful updates and total cost. No global deletion or production gate.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Public-only research fixtures, offline replay and opt-in hosted CPU routes.

## Technical context

#97, #134, #166, #190; existing exact receipt and CPU tooling.

## Open questions

Can semantic reuse improve over exact identity without missing material updates? Is any avoided downstream work sufficient to pay for the additional decision?
