# Proposal: public-cloud-discovery

## Motivation

#134: repeated successful Vercel public research pilots still depend on
operator-built source lists and candidate bytes.

## Proposed solution

A bounded portable public GitHub discovery module chooses diverse
research issues, retrieves anonymous evidence and emits an unaccepted
PUBLICATION_SAFE candidate with exact digest and source manifest.
Keep explicit admission separate; reuse the existing core and journal.

## Specs affected

### New specs

None.

### Modified specs

- `default:worker/core-contract`: existing evidence and authority boundaries; no normative change.
  - Depends on (added): none

## Impact

Read-only candidate discovery. No model invocation, private access,
automatic admission, scheduling, storage migration or production change.
