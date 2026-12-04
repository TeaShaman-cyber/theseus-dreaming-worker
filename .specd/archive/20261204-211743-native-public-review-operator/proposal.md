# Proposal: public evidence operator review

## Motivation

#211: turn the accepted native evidence preparation into an operator-usable review with the existing worker. Stop extending language calibration as a separate goal.

## Current behaviour

Native archive verification and exact lookup exist; Pilot2 already accepts public evidence but lacks a bridge for these actual records.

## Proposed solution

Read-only CLI prepares a PUBLICATION_SAFE request from the verified fixed native archives with immutable source references, omissions and exact hashes. Use existing Pilot0 and Pilot2, no new inference stage. Run a bounded manual review and preserve evidence-linked operator conclusions.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; operator composition witness.
  - Depends on (added): none

## Impact

Operator preview and explicitly admitted manual public inference only. No production, scheduler, canonical memory, automatic skip or source authority change.

## Technical context

#211 follows #190, accepted #204 and #208. Two-family existing Pilot2.

## Open questions

Are the resulting candidate statements useful for deciding the next actual verification? Which are supported by the evidence and which remain uncertain?
