# Proposal: exact native property retrieval

## Motivation

#190 NIM compact diagnostic preserved eight shared facts but substituted a
bundle fingerprint for a member hash. Q10 also requires a journal detail.

## Current behaviour

Native packet includes source locators, not all exact properties.

## Proposed solution

Offline typed requests against verified fixed archive sources. Return exact
property with scope and source witness or explicit UNKNOWN; no model needed.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Public research only; no runtime, memory or authority changes.

## Technical context

#190, #204, PR207 and its frozen NIM receipts.

## Open questions

Does exact lookup recover the two omitted values without whole archive expansion?
