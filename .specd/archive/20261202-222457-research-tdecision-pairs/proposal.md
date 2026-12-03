# Proposal: research-tdecision-pairs

## Motivation

#166: embeddings improve candidate recall but Phi-4 Mini selected wrong evidence pairs on incomplete packets. T-Decision phase A (#180) is complete; test incremental value for evidence selection, not truth.

## Current behaviour

SS #392 has 51 frozen public synthetic candidate packets and observed Phi-4 outcomes. No decision model qualified for production; source identity and coverage remain deterministic.

## Proposed solution

Use the exact archived packets to compare T-Decision 0.8B typed pair selection with historical Phi-4 outcomes and deterministic DEFER. Preserve exact outcomes, probabilities and costs; retain negative evidence.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Research scripts, tests and existing isolated opt-in CPU workflow only.

## Technical context

#166/#180, SS #392. Reuse pinned public Q8_0 and official adapter/runtime; 51 packets, eight deterministic deferrals, 43 decision questions. No threshold tuning, private history or production policy.

## Open questions

Does typed selection reduce unsupported pairs without losing available correct pairs? Is native bilingual selection useful and CPU cost acceptable?
