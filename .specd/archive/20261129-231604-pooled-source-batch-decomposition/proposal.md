# Proposal: pooled-source-batch-decomposition

## Motivation

Issue #141: runPooledSourceBatch has CRAP 41 and cognitive complexity 34. Simplify verification of each selected work result while preserving checkpoint custody.

## Current behaviour

The batch visits each selected work once, enforcing the actual callback budget and rotation. It verifies the returned summary before retaining it, then verifies completion custody before allowing subsequent work. 22 focused tests pass.

## Proposed solution

Extract private synchronous validation and outcome classification helpers. Keep the original awaits, summary insertion order, budget accounting and acknowledgement branches.

## Specs affected

### New specs

None.

### Modified specs

- `default:ledger/postgres-storage` — no normative change.
  - Depends on (added): none
- `default:intake/session-search-boundary` — no normative change.
  - Depends on (added): none

## Impact

One runtime module and focused tests. No new source permission, route, inference, retry or storage operation.

## Technical context

Original pooled source batch archive and linked source boundary requirements govern this refactor. The implementation link names the fixed-pair runSourceBatch, not the pooled symbol; do not infer complete traceability from that link.

## Open questions

Actual quality improvement awaits hosted measurement.
