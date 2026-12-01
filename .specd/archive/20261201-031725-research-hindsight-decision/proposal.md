# Proposal: research-hindsight-decision

## Motivation

#166: user requests Hindsight's specialized decision model on CPU.
DeBERTa failed all twelve neutral examples in the new bilingual diagnostic.

## Current behaviour

No observed Hindsight CPU execution or matched comparison.

## Proposed solution

Use the official pinned Transformers DecisionModel on a hosted CPU
runner and the frozen bilingual fixture, with one three-way choice each.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Bounded research job and receipts; no production model stage or authority change.

## Technical context

#166, #172. Hindsight revision 75ac8fbc27d29b4a10a0dedc84ccfce9e71cc7f7.
Compare exact cases; prior DeBERTa hardware differs.

## Open questions

CPU feasibility, accuracy per class, Russian transfer, resource costs.
