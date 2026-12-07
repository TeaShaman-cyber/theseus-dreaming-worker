# Proposal: history-public-selection

## Motivation

Issue #134: replace manual selection of public records with a bounded operator pass over an already verified local Session Search snapshot. Real trial found seven public issue references from twenty independent conversations. Private content must remain local.

## Current behaviour

Public pilot packets are operator-selected. Existing Session Search readers and recovery receipts already support verified local snapshots.

## Proposed solution

A read-only operator CLI reuses those validators/readers and selects allowed project issue links; it writes private lineage and a separate public reference list. This is not an unattended reader or a model-call path. Existing Pilot2 remains unchanged.

## Specs affected

### New specs

None.

### Modified specs

- `default:worker/core-contract`: existing evidence/interpretation separation; no normative changes.
  - Depends on (added): none

## Impact

No deployment, privilege change, model calls, new database or private egress. Local snapshot freshness is unknown.
