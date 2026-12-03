# Proposal: research-quantitative-binding

## Motivation

#184 showed exact interval evaluation on oracle-bound inputs. #186 tests the missing text binding operation, with explicit abstention rather than inferred provenance.

## Current behaviour

The quantitative predicate accepts typed scope and exact quantities, not natural language.

## Proposed solution

Compare full-record bilingual grammar and relaxed substring ablation on a frozen authored development/challenge corpus plus historical cases.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Offline research only; no new dependencies, model calls, storage or runtime changes.

## Technical context

#97, #166, #184, #186; pinned historical A/B2 text and exact predicate.

## Open questions

Which known forms bind safely and which semantic forms remain unsupported?
