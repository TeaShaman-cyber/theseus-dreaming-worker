# Proposal: research-bilingual-nli

## Motivation

#166: dedicated encoder is promising on SNLI and authored English pairs. Its Russian engineering transfer is unknown.

## Current behaviour

Pinned English DeBERTa encoder has only English comparison receipts.

## Proposed solution

Evaluate 36 new authored paired English/Russian engineering examples, with balanced support, contradiction and neutral labels.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Research only, exact receipts. No production model stage, paid inference, real history or authority change.

## Technical context

#166 and #171. Use the same pinned CPU model and tokenization, no thresholds or tuning.

## Open questions

Independent language-domain generalization and confidence calibration remain unknown.
