# Proposal: research-snli-transfer

## Motivation

#166: insufficiency-first prompting improved authored synthetic examples. Test transfer to independently annotated examples without tuning on their outcomes.

## Current behaviour

Two archived Phi4 comparisons use project-authored labels.

## Proposed solution

Use a frozen hash-selected balanced 30-row sample from the public Stanford SNLI test split. Compare both prior prompts with identical NLI framing and matched evidence.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Research dataset attribution, bounded CPU test, replay and archived results only.

## Technical context

#166. Stanford SNLI CC BY-SA 4.0; text entailment is not source authority; training contamination unknown.

## Open questions

Real Dreaming Worker semantic accuracy and independent source coverage remain unknown.
