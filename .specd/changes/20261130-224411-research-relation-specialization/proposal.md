# Proposal: research-relation-specialization

## Motivation

#166: investigate whether small, independent cognitive tasks help a small model.
Earlier #97 pilots found weak premise binding and graph retrieval control.

## Current behaviour

Existing research measures typed evidence preparation and model binding, not
unified versus decomposed semantic relation classification.

## Proposed solution

Compare one ternary relation question to two independent binary questions
on identical authored evidence using the same pinned Phi4 CPU runtime.
Keep scope/exact-text deterministic controls and account for all calls.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Research fixtures, tests, bounded hosted CPU experiment, archived receipts only.
No production stage, external inference service, private history or new authority.

## Technical context

#166; use the existing hosted loopback transport from evidence-workspace/pilot.py.
Separate classification quality from syntax and total resource cost.

## Open questions

Generalization, model choice, and benefit on real independently labeled evidence.
