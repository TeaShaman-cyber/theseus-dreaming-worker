# Proposal: research-tdecision-packet-sufficiency

## Motivation

#166 B1 (#181) reduced unsupported decisions but grounded pairs did not improve (6 vs 7 historical Phi-4). Test packet-level sufficiency without removing candidates.

## Current behaviour

No decision model qualified. Existing A/B1 frozen receipts and deterministic readout are merged. Selection and sufficiency are distinct operations.

## Proposed solution

Evaluate T-Decision 0.8B on 51 frozen SS #392 packets and 24 newly authored bilingual diagnostic packets. Preserve all candidates; report full/partial/none and raw distributions, not acceptance. Empty packets need no model. A subsequent matched downstream experiment is separate.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Research-only script, tests, fixtures, isolated CPU workflow and receipts.

## Technical context

#166, #180, #181, SS #392. Historical coverage labels are proxies from exact gold overlap, not adjudicated semantic sufficiency. Fresh diagnostic cases are not independently adjudicated holdout. No threshold fitting, private data, production or paid API.

## Open questions

Can the model identify full evidence without conflating negative answers with insufficiency, or partial evidence with absence? Does the signal warrant a matched downstream advisory experiment?
