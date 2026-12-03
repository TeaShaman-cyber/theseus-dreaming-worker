# Proposal: research-public-refresh-utility

## Motivation

#190 found that Clef could omit two of eleven deep reviews without missing the seven labeled material updates. This is only a routing diagnostic. Measure the actual downstream artifacts and saved work.

## Current behaviour

The exact-source replay control and four decision-model routes are frozen. No skip gate is admitted.

## Proposed solution

Run one matched generative baseline on all eleven residual public-record pairs. Score the actual scoped candidate update/retain/defer content against predeclared semantic rubrics. Replay frozen decision routes on the same outputs and sum measured stage costs.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Public-only, pinned CPU research. No production, paid inference, new data store or source admission.

## Technical context

#190, #134, #166; archived Clef and CPU results; existing Phi-4 local runtime.

## Open questions

Does Clef preserve useful actual downstream updates, and do the avoided generative calls outweigh its own cost?
