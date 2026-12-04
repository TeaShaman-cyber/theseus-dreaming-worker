# Proposal: deterministic property selection calibration

## Motivation

Exact property lookup recovers the missing archive values; selecting the
scope and property is a separate unresolved problem.

## Current behaviour

PR208 uses author-bound keys, not question-to-key selection.

## Proposed solution

Compare a conservative bounded text grammar with permissive keyword matching
on new author-labeled requests over the existing verified archive.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Offline research only; no runtime or authority change.

## Technical context

#190, PR207, PR208.

## Open questions

Which requests are safely bound, which are missed, and which are ambiguous?
