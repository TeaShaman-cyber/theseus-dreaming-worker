# Proposal: bounded-reasoning-effort

## Motivation

#134 substantive cloud test: HTTP200, 8192 output tokens including 7136
reasoning, no validated proposal (OUTPUT_BUDGET_EXHAUSTED).
The model catalog advertises reasoning support. The existing client
does not expose an explicit reasoning effort hint.

## Proposed solution

Optional typed reasoning effort passed through the existing chat
adapter; preserve default wire behavior when unspecified. Provider
support and effective effort remain runtime evidence, not guarantees.

## Specs affected

### New specs

None.

### Modified specs

- `default:worker/core-contract`: existing bounded execution contract; no normative change.
  - Depends on (added): none

## Impact

No retry, work identity, journal, eligibility, deployment or default policy change.
