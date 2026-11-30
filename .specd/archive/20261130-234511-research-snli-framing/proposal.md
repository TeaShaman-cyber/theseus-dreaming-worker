# Proposal: research-snli-framing

## Motivation

#166: the insufficiency-first prompt failed to transfer to independently
annotated SNLI; it missed all ten contradictions. Determine whether plain
task framing and removal of synthetic metadata change this behavior.

## Current behaviour

Frozen SNLI comparison has two engineering-framed prompts with 17/30
and 15/30 correct. No plain NLI control.

## Proposed solution

Compare two predeclared plain NLI input forms on the identical frozen
30 pairs. Use the archived predictions as historical comparison only.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Research code, bounded hosted CPU experiment and preserved receipts only.
No production stage, paid inference, real history or authority change.

## Technical context

#166, #169, run 46537829440. Same sample is diagnostic, not new held-out
validation. Deterministic scope gates cannot classify these textual pairs.

## Open questions

Prompt sensitivity, label bias, training contamination and real corpus transfer.
