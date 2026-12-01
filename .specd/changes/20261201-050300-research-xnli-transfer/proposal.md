# Proposal: research-xnli-transfer

## Motivation

#166: the authored bilingual diagnostic suggests Azure translation helps some small models. Verify transfer on independent human-annotated XNLI examples.

## Current behaviour

Previous translation tests reuse engineering examples. No external bilingual comparison exists.

## Proposed solution

Use a frozen, balanced deterministic selection from XNLI test, compare original Russian, Azure English and reference English. Separate relation quality from stopping policy.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Bounded noncommercial research, no production or authority change.

## Technical context

#166, #177. XNLI CC BY-NC 4.0; no third-party text redistribution. Public model training overlap unknown.

## Open questions

Translation gain, remaining false decisive judgments, external validity.
