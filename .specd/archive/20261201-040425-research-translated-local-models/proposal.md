# Proposal: research-translated-local-models

## Motivation

#166: Azure translation improved Clef-flash but not Clef. User explicitly retains Hindsight and DeBERTa comparison.

## Current behaviour

Frozen bilingual diagnostics and translation batch exist; neither local model has seen the machine translations.

## Proposed solution

Evaluate both models on the 18 frozen machine-translated pairs and compare historical matched controls.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Bounded research only, no production dependency or authority.

## Technical context

#166, #172, #174, #176. Reuse fixed translation and existing CPU protocols.

## Open questions

Language transfer, sufficiency errors and translation fidelity.
