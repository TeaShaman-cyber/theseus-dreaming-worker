# Proposal: research-clef-refresh

## Motivation

#190 found zero marginal safe reuse for Hindsight and one or two missed material updates for T-Decision. Compare the same frozen public knowledge-refresh tasks with Clef and Clef Flash.

## Current behaviour

Exact identity reuse is sufficient for three replay controls, not four semantic repeats. No tested model qualifies as a skip gate.

## Proposed solution

Use existing public fixture and identical typed request except model selector. Replay the three exact duplicates without inference. Record 22 hosted responses, source, usage and errors.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; offline research.
  - Depends on (added): none

## Impact

No production change or paid overage intended. Existing hosted model route only; no private data.

## Technical context

#190, #134, #166; pinned local baselines and existing Clef research transport.

## Open questions

Does either hosted model produce incremental safe reuse on the matched diagnostic?
