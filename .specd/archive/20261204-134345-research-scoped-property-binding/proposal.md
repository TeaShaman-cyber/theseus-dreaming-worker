# Proposal: scoped property comparison

## Motivation

#201 replicated a shared wrong-scope UPDATE. #97 already distinguishes
eligible evidence from semantic interpretation. Test that boundary on real
public records before adding another model.

## Current behaviour

A free-text focus mixes reported measurements, lifecycle, artifact revision
and intended research direction.

## Proposed solution

Compare explicit, author-bound properties within a registered selected
scope. Preserve missing or incompatible observations as unresolved.
Measure conditional applicability, not automatic extraction accuracy.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Public records only; no external model work or production authority.

## Technical context

#97/#190, #197 and #201 archives.

## Open questions

Which scoped comparisons are determined by already bound observations?
