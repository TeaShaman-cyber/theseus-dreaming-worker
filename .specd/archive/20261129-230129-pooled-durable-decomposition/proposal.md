# Proposal: pooled-durable-decomposition

## Motivation

Issue #141: runPooledDurablePilot2 has measured CRAP 44.07 and cognitive complexity 45. Separate cohesive operations to make journal/inference boundaries readable.

## Current behaviour

The executor combines policy validation, completion custody, cooldown selection, exact START acknowledgement, one model callback and completion recovery. Existing 21 focused tests pass.

## Proposed solution

Extract private completion classification, cooldown merging and one attempted perspective execution. Preserve original evaluation order, await boundaries, error classification, callback accounting and durable writes. No new public API.

## Specs affected

### New specs

None.

### Modified specs

- `default:ledger/postgres-storage` — no normative change.
  - Depends on (added): none

## Impact

One runtime module and focused behavior witnesses. No deployment, authority, provider, budget, retry or storage changes.

## Technical context

Explicit resumable pooled execution, pooled completion custody and same-plan finite provider cooldown remain authoritative. No existing native implementation link found for this module; scope is selected from the original pooled execution archive and canonical requirements, not an inferred link.

## Open questions

Measured improvement awaits hosted QA.
