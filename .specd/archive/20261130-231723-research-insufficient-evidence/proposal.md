# Proposal: research-insufficient-evidence

## Motivation

#166: the unified Phi4 relation classifier got 8/12 but falsely classified every neutral pair. Binary decomposition was worse.

## Current behaviour

The archived unified comparison has no prospective explicit eligibility gate or insufficiency-focused prompt comparison.

## Proposed solution

Use twelve new authored pairs, compare the original unified prompt with an insufficiency-first prompt and deterministic scope/role gate, measuring paired residual performance and total cost.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Research-only bounded CPU trial. No runtime, authority, private history or paid inference changes.

## Technical context

#166. Prior trial 46530371019, frozen source 686b64a; new labels frozen before execution. Use the same model, alphabet, transport and evidence for matched residual pairs.

## Open questions

Real corpus transfer and independently labeled semantic quality remain unknown.
