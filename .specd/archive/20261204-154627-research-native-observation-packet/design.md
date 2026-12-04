# Design: native observation composition

## Non-goals

No universal event parser, knowledge truth judgment, new inference,
production gate, automatic skip or memory promotion.

## Affected areas

- Existing Birch v5/v6 offline research verifiers: expose structured outputs.
- research/runs/20261204-native-observation-packet/
- test/native-observation-packet.test.mjs

## Approach

Use existing manifest-bound archive verification and journal replay.
Return journal observations only after original assertions pass.
Assemble six separate records for two artifact cases (content and
lifecycle each) and two journal runs. Keep subject, role, source archive
digest, verification boundary, coverage, value and omissions explicit.
Do not collapse completion of verification into completion of execution.
No implied comparison across different analysis versions. No aggregate
truth score. Independent discovery remains required. Fixed source paths,
no model input or writable runtime. Compare serialized packet bytes to
the distinct archived inputs used, including manifest-listed dependencies;
not a fair prompt baseline or measured compute savings.

## Key decisions

No generic dispatcher or plugin framework; existing validators remain
the authority for their narrow checks. Offline archive consistency is
not fresh external state verification. Semantic support UNASSESSED.

## Trade-offs

Four previously known source cases; scope selection fixed by researcher.
Compact summaries omit full source evidence; exact locators retained.
No claim of automatic scope binding or independent scientific validity.

## Spec impact

No-op deltas.

## Testing

Existing journal and artifact verifiers, new fixed-packet regression
checks for independent scopes and partial/missing evidence. Archive replay.

## Observed disposition

Six distinct observations across four fixed historical cases. Native
verifier exports preserve actual checked journal state and exact manifest
identity. Compact packet 5842 bytes; referenced direct archives and
manifest-listed files 129620 bytes, not a matched prompt baseline.
Four new regression tests and existing verifier negative cases passed.
No generic combination or selection operator, model inference, production
admission or measured savings.
