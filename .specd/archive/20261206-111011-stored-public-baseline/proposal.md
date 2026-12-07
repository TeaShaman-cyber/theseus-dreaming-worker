# Proposal: stored-public-baseline

## Motivation

#134: two independent cloud invocations must hand off exact candidate custody without transporting the packet again.

## Current behaviour

Discovery stages unaccepted bytes. Existing explicit baseline execution requires caller-supplied bytes.

## Proposed solution

A trusted explicitly invoked digest-based composition recovers the candidate and delegates to the existing readback-first baseline. Missing or invalid custody stops before provider selection.

## Specs affected

### New specs

None.

### Modified specs

- `default:worker/core-contract`: existing evidence and authority boundary; no normative change.
  - Depends on (added): none

## Impact

Portable runtime composition and existing real PostgreSQL QA. No scheduler, new endpoint, implicit approval, private source or production change.
