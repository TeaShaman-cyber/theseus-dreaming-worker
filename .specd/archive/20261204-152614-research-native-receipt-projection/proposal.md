# Proposal: native receipt projection

## Motivation

#202 requires manual bindings; broad semantic scope remains unresolved.
#190 readback establishes identical manifest-bound R04/C15 artifacts.
Test direct structured observation preparation inspired by PyBot, without
a new language parser or model stage.

## Current behaviour

Text-based refresh mixes result content and lifecycle.

## Proposed solution

Compare explicit bundle dependencies and separate lifecycle observations.
Only exact declared bundle scope can be reused; retain event provenance.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Public-only research. No production, permission or memory promotion.

## Technical context

#190/#97/#163, Repo Search #265, Session Search #395.

## Open questions

Can native observations remove repeated interpretation of artifact-bound
content without suppressing new lifecycle evidence?
