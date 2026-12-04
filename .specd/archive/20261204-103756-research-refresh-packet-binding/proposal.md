# Proposal: research-refresh-packet-binding

## Motivation

#190 found eight and five action/content-correct hosted results but only
two and one strict results. #54 separates reasoning from serialization.
Input-packet identity is already deterministic and must not be conflated
with claim support.

## Current behaviour

The research prompt asks the model to reproduce PI markers. Its parser
binds both inputs after a literal marker match, while format and content
failures remain separate.

## Proposed solution

Evaluate a research-only action/claim interface whose input custody is
bound by code. Keep prior marker assertions intact in retrospective
diagnostics and never repair them into verified citations.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Public-only, existing free research routes; no production or memory writes.

## Technical context

#190, #54; archived hosted comparison and frozen public-record rubric.

## Open questions

How much loss is caused by redundant serialization, and does removing it
improve useful downstream output without inventing evidence support?
