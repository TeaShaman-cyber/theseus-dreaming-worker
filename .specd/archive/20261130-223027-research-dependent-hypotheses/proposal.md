# Proposal: research-dependent-hypotheses

## Motivation

#97: independent local semantic refresh does not cover dependent candidate interpretations. Prior graph closure and exact certificate studies show the importance of retaining provenance and alternatives.

## Current behaviour

Research handles fixed rule evaluation and atom-local request identity, not transitive candidate identity.

## Proposed solution

Compare full fresh evaluation with exact transitive dependency identity reuse and a deliberately incomplete value-only key. Reject incomplete graph scope and roster; distinguish cyclic and missing dependencies from assessed unknown.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Research code, fixtures, and reproducible observations. No production cache, inference or authority changes.

## Technical context

#97. Only independently authored bounded synthetic graphs and deterministic candidate transforms. No actual model call or completeness claim about real history.

## Open questions

Real semantic dependency extraction and semantic accuracy remain unmeasured.
