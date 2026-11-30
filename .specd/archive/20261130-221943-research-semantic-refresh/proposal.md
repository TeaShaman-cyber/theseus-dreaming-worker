# Proposal: research-semantic-refresh

## Motivation

#97 and Model Usage Lab #30/#31 at 86591c5d3841d64854559ea7b3d9271e74fe3498.
Matching graph traversal does not prove complete graph extraction; a previously
cited source can stay unchanged while new counterevidence invalidates a claim.

## Current behaviour

Research prepares eligible typed/prose evidence and admits model premise artifacts.
No reuse of semantic interpretations is demonstrated.

## Proposed solution

Compare full refresh, deliberately unsafe cited-source-only reuse, exact whole
snapshot reuse and exact atom-local input reuse on frozen synthetic transitions.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Research code and observations only. No production state, inference, authority or
provider changes.

## Technical context

#97. Only independent synthetic obligations; no claim that real semantic
interpretation decomposes into independent atoms.

## Open questions

Real model behavior and real corpus coverage remain unmeasured.
