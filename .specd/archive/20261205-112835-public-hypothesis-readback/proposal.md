# Proposal: public-hypothesis-readback

## Motivation

#134 and PR214. A real public analysis has one validated perspective and
three typed provider failures. The operator should be able to discuss that
candidate without rerunning inference or pretending a partial run is complete.
Sonar S8707 identifies CLI-controlled file reads in the new launcher.

## Proposed solution

Use bounded standard input instead of CLI-controlled filesystem paths.
Add a strictly read-only projection of the existing validated pool journal
and independently verified completion, preserving partial status and failures.

## Specs affected

### New specs

None.

### Modified specs

- `default:worker/core-contract`: existing disagreement and provenance requirements; no normative change.
  - Depends on (added): none

## Impact

Operator tool only. No new ledger, source permission, production deployment,
unattended trigger, publication or canonical-memory authority.
