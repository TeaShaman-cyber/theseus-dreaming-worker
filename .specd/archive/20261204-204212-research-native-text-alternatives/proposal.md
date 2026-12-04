# Proposal: bounded text alternatives

## Motivation

C21 revealed that first-clause binding can discard an explicit alternative. The structured resolver preserves supplied branches but cannot discover them.

## Current behaviour

Single-clause binding and author-supplied alternative envelopes are separate research controls.

## Proposed solution

Extract explicit repeated scope clauses from a bounded grammar with literal witness offsets; preserve unresolved clauses and unknown roster. Compare with first-clause extraction on fresh labeled text.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Offline research only; no model dispatch, runtime or authority change.

## Technical context

#190, PR210, alternative resolver 391d23a.

## Open questions

Which branches can be recovered deterministically, and which explicit or implicit alternatives are missed?
