# Proposal: explicit scope constraint validation

## Motivation

The bounded model study chose an artifact hash for D20 despite an explicit lifecycle scope. Valid source custody did not imply correct intent.

## Current behaviour

Exact property lookup validates a selected typed key; candidate selection does not enforce explicit query constraints separately.

## Proposed solution

Separate typed constraint validation from bounded text binding. Evaluate pre-filtering and a post-selection veto on frozen examples and archived decisions. No claim of general natural-language parsing.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Offline public research only. No runtime, authority or memory changes.

## Technical context

#190, accepted #208, PR209 and frozen disambiguation study 13bd19a.

## Open questions

Which explicit constraints are bound, missed, or incorrectly bound? Does the exact guard reject incompatible candidates without excluding compatible ones?
