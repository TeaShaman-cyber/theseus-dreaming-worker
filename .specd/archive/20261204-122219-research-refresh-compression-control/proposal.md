# Proposal: refresh compression control

## Motivation

#197 correct format 10/10 but substantive rubric 4/10. Missing distinctions
are present in the input. Isolate the explicit 50-word compression instruction
before adding further processing.

## Current behaviour

Fresh packet-v1 asks for one or two short sentences, at most 50 words.

## Proposed solution

Repeat the ten cases, changing only that instruction. Keep the existing
input packet, parser, native generation ceiling and provider profile.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Public-only research, no production or memory admission.

## Technical context

#190, #197; unchanged frozen rubric and source records.

## Open questions

Does a less compressed answer retain more scope-relevant facts?
