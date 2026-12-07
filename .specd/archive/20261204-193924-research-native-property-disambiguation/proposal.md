# Proposal: bounded candidate disambiguation

## Motivation

The frozen selection calibration found four missed positive intents for
strict grammar and six incorrect negative selections for keyword matching.
Exact value retrieval cannot correct a wrong semantic binding.

## Current behaviour

Strict grammar and keyword selection are separate offline baselines.

## Proposed solution

Compare both baselines with strict-first candidate disambiguation: one
bounded model batch only for unresolved requests with nonempty candidate sets.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Public research only; no runtime adoption, automatic authority or memory change.

## Technical context

#190, accepted #208, selection PR209, previously verified NIM profile.

## Open questions

Candidate coverage, conditional semantic accuracy and incremental value.
