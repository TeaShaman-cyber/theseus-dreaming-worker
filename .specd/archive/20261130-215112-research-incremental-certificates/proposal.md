# Proposal: research-incremental-certificates

## Motivation

#97: exact decision certificates (#162) reduce current witnesses but do not yet measure refresh costs after evidence changes.

## Current behaviour

Certificate probe computes from full authored snapshots.

## Proposed solution

Compare exact snapshot differences and dependency-selective recomputation with a full independent rebuild after each transition. Preserve changed provenance even when states and verdict remain unchanged.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Synthetic research only, no production state, model calls, data ingestion or authority changes.

## Technical context

#97 comment 7292978243; already-bound states, not semantic extraction. Full snapshot comparison cost remains; savings measured as policy recomputations, not latency or token savings.

## Open questions

Representative production dependency fanout and safe persistence are unmeasured.
