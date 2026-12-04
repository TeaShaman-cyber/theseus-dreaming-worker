# Proposal: preserve alternative typed interpretations

## Motivation

The explicit-constraint study C21 bound the first scope clause despite a later alternative. A valid lookup cannot establish which interpretation was intended.

## Current behaviour

Single conjunctive typed constraint filter and provisional text binding; unsupported scopes and ambiguous natural language can be collapsed prematurely.

## Proposed solution

Offline structured alternatives control. Preserve every supplied branch, including unresolved and unsupported branches. Compare premature first-supported-singleton choice with conservative conditional common-key resolution.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Research only; no new runtime, authority, model dispatch or memory changes.

## Technical context

#190, accepted #208/#209, PR210 and prior explicit-constraint study 0cd6b10.

## Open questions

Which branches yield the same exact key? Which remain unresolved, unsupported or multi-key? How often would discarding alternatives create an unjustified selection?
