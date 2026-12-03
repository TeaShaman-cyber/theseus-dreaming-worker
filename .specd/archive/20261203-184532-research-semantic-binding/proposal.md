# Proposal: research-semantic-binding

## Motivation

#186 accepts 23/38 valid records with no unsafe accepts on its authored corpus. Relaxed substring search adds 16 unsafe accepts and no recall. Test source-anchored semantic selection on residuals.

## Current behaviour

Known-format deterministic binding and exact scoped arithmetic exist as research witnesses. Unrecognized prose remains unbound.

## Proposed solution

Freeze a bounded lexical candidate roster with exact field spans. Preserve strict grammar successes. Compare first candidate, always-defer, oracle coverage and T-Decision selection on the same roster, with fresh authored controls.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Offline public synthetic research and opt-in hosted CPU experiment only.

## Technical context

#97, #166, #184, #186, #188; reuse pinned T-Decision Q8 runtime and shared readout.

## Open questions

Does semantic selection add safe useful bindings over conservative grammar? Is lexical candidate coverage the actual bottleneck?
