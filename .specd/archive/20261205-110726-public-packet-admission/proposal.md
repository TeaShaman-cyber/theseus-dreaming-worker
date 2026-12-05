# Proposal: public-packet-admission

## Motivation

PR #214 review correctly identifies that a prepared, nonempty packet is
currently marked accepted and can be passed directly to a non-durable
runner repeatedly. Issue #134 needs explicit operator admission and
existing durable work identity/replay, not a new ledger.

## Proposed solution

Preparation emits an unaccepted candidate and uses anonymous public
GitHub reads. A separate bounded operator command admits exact candidate
bytes only on an explicit digest match and composes the existing pooled
Postgres runner. It checks persisted work before fresh model catalog
queries or inference.

## Specs affected

### New specs

None.

### Modified specs

- `default:worker/core-contract`: existing evidence gate and durable work identity; no normative change.
  - Depends on (added): none

## Impact

No new storage, deployment, unattended reader, private data scope or
canonical-memory promotion. Operator supplies an authorized existing
laboratory ledger connection; no database setup or credential provisioning.
