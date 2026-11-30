# Proposal: explicit-runtime-string-order

## Motivation

Issue #145: four runtime S2871 findings. Preserve the exact existing UTF-16 ordering rather than introduce locale-dependent canonical fingerprints.

## Current behaviour

Three serializers order object keys lexicographically by UTF-16. Model discovery deduplicates and sorts string IDs using the same ordering. Source handoff separately compares session IDs by Unicode code point.

## Proposed solution

Use an explicit typed code-unit comparator for these four existing sorts. Do not change the handoff ID comparator or serializer semantics. Fix the smoke test's optional argv typing without changing its three configurations.

## Specs affected

### New specs

None.

### Modified specs

- `default:worker/core-contract` — no normative change.
  - Depends on (added): none
- `default:intake/session-search-boundary` — no normative change.
  - Depends on (added): none

## Impact

Four runtime call sites, one pure comparator and offline tests. No wire schema, identity, route authority or model execution change.

## Technical context

Existing source handoff and batch receipt implementation links apply. Dry-run and gateway links were not found; this is scoped to deterministic exact comparison and core portability, not new provider semantics.

## Open questions

Hosted scanner and mutation evidence pending.
