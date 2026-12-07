# Proposal: thin native observation composition

## Motivation

#203 separated manifest content and merge lifecycle. Existing Birch
journal replay establishes execution facts. Compose these observations
without duplicating validators or asking a model to reconstruct them.

## Current behaviour

Native verifiers expose separate research outputs.

## Proposed solution

A fixed read-only composition diagnostic using structured verifier results.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Public research only; no production or memory promotion.

## Technical context

#190/#97, #203, Birch live v5 and v6 archives.

## Open questions

Can the same packet carry distinct evidence roles without masking omissions?
