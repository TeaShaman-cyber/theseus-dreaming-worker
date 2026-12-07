# Proposal: canonical-public-admission

## Motivation

#134 and PR214 review: equivalent evidence with different ordering can
create distinct work identities; a catalog check can expire while a durable
START is being written. Both matter for recurring public pilots.

## Proposed solution

Canonicalize validated public evidence before deriving work and packet
identities; ensure preparer produces the same order. Check the original
catalog expiry again before physical inference. Preserve the existing
actual public work identity and fail closed on expired dispatch authority.

## Specs affected

### New specs

None.

### Modified specs

- `default:worker/core-contract`: existing evidence gate and explicit cost boundary; no normative change.
  - Depends on (added): none

## Impact

No new model routes, source authority, storage or deployment.
