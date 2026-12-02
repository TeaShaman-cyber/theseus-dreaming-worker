# Proposal: research-tdecision

## Motivation

#166: Russian engineering evidence and insufficient evidence remain hard for Hindsight/Clef/DeBERTa. Owner requests testing T-Decision and subsequent retrieval/decision composition.

## Current behaviour

Historical synthetic diagnostics, no production model qualified. Existing public runner path for Hindsight does not support T-Decision.

## Proposed solution

Compare pinned T-Decision 0.8B on the same frozen 36 bilingual and 18 translated cases using official decision adapter and CPU llama.cpp. Retain raw label distributions, selective errors and cost. Hybrid retrieval comparison is a subsequent conditional research phase.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Research scripts, tests, bounded opt-in runner and receipts only.

## Technical context

#166, #174, #177 and Session Search #390. Existing exact checks and counterevidence scope remain mandatory; score is advisory. T-Decision published tested llama.cpp commit 4c92c5bf; b12695 release absent. No weights on exe.dev.

## Open questions

CPU feasibility, full label readout, native Russian selective errors and comparative costs.
