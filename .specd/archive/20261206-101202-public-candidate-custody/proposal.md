# Proposal: public-candidate-custody

## Motivation

#134: accepted cloud discovery still requires transferring candidate bytes between invocations.

## Current behaviour

The candidate is unaccepted and its digest is returned; the durable journal only begins after explicit admission.

## Proposed solution

Store and read exact unaccepted public candidate bytes by digest using the existing PostgreSQL environment. Admission stays separate.

## Specs affected

### New specs

None.

### Modified specs

- `default:worker/core-contract`: existing authority boundary, no normative change.
  - Depends on (added): none
- `default:ledger/postgres-storage`: public candidate custody before admission.
  - Depends on (added): none

## Impact

One append-only table and portable adapter. No migration on live infrastructure, inference, scheduler or private reader.
