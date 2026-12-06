# Proposal: public-source-version

## Motivation

#134: the public discovery cycle currently depends on a manually supplied root exclusion list and can select the same material after restart.

## Current behaviour

Candidate custody survives restart, but it is not evidence that a source was analyzed. Permanent root exclusion also hides later changes.

## Proposed solution

Use exact bounded excerpt version identities derived from verified prior public analysis readbacks. Select a different eligible issue when the same version is seen; changed evidence remains eligible.

## Specs affected

### New specs

None.

### Modified specs

- `default:worker/core-contract`: distinguish known analyzed excerpt versions from roots and pending candidates.
  - Depends on (added): none

## Impact

Portable discovery, existing PostgreSQL candidate readback and journal. No new database migration, inference, admission, scheduler or private data access.
