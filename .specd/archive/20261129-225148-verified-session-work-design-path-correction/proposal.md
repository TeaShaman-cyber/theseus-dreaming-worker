# Proposal: verified-session-work-design-path-correction

## Motivation

Issue #141: Sonar reports cognitive complexity 45 and CRAP 54 for prepareVerifiedSessionWork on main fee6934. Split independent validation responsibilities, not the authority model.

## Current behaviour

One function validates page identity, message metadata, text reconstruction, cursor continuity, budgets and output construction. Existing 20 tests pass.

## Proposed solution

Extract pure internal page-binding, segment-binding, text-admission and continuation validators. Keep the original ordered loop, mutable local state and result construction; avoid extra public API or classes. Preserve exact rejection order, reason codes, fingerprints and evidence.

## Specs affected

### New specs

None.

### Modified specs

- `default:intake/session-search-boundary`: no normative changes.
  - Depends on (added): none

## Impact

One runtime module and focused tests. No source authority, transport, model, storage, budget or lifecycle changes.

## Technical context

The existing requirement Verified selected session evidence and its scenarios remain authoritative. A valid digest is not authentication. Use behavior parity witnesses, required canonical QA, mutation tests and exact-head review.

## Open questions

None within this refactor. Actual metric improvement awaits hosted measurement.
