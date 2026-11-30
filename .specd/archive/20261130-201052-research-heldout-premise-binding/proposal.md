# Proposal: research-heldout-premise-binding

## Motivation

#97's prepared evidence pilot measured savings on designed cases, not held-out prose. #155's tiny-model tests do not establish reliable semantic decoding.

## Current behaviour

Known typed receipts are resolved deterministically; eligible prose is unresolved. Existing examples have limited variation in attribution, modality and conflict.

## Proposed solution

Freeze six new synthetic snapshots and independent state/reference gold. Compare deterministic preparation, raw model binding and residual model binding, preserving unknown and unassessed separately. Try one bounded catalog-zero route; after its observed HTTP400, separately evaluate a previously pinned hosted CPU model.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; evaluate the existing deterministic sufficiency and evidence boundaries.
  - Depends on (added): none

## Impact

Research harness, fixtures, offline tests and receipts only. No runtime, storage, policy or authority change.

## Technical context

Issue #97 comment 7290519831. Reuse existing preparation/admission and clean-source guard. Up to 12 sequential calls with explicit zero catalog and observed usage; no retries, paid fallback or private history. This is a new synthetic set, not independently human-labeled or real-world held-out data.

## Open questions

None blocking the bounded research comparison. Actual generalization remains unknown.
