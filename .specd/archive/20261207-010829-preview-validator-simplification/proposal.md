# Proposal: preview-validator-simplification

## Motivation

Hosted mutation run 47723782453 scored 97.93% with eight survivors. The survivors are redundant guards and unreachable fallback outcomes, not permission to weaken QA.

## Current behaviour

Digest length duplicates an anchored exact-length regex; null is returned by either record-validation branch; key JSON parse failure and missing data share the same outcome. The pinned literal always ends in :free. All ineligible results carry a reason. Missing request URL cannot select an action under either fallback.

## Proposed solution

Simplify those redundant expressions, retain exact digest and fail-closed eligibility behavior, and represent failure reasons and the free model suffix in the type system. Keep the existing 100 percent mutation gate.

## Specs affected

### New specs

None.

### Modified specs

- `default:worker/public-preview-runtime`: no requirement change.
  - Depends on (added): none

## Impact

Preview runtime and regression tests only. No route, provider, access or deployment change.

## Technical context

Existing Node 22 tests and hosted mutation receipt; no new dependencies.

## Open questions

Exact-head hosted mutation/review results remain pending.
