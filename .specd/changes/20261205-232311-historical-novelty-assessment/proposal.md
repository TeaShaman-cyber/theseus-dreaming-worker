# Proposal: historical-novelty-assessment

## Motivation

#219: a schema-valid hypothesis can repeat its own source or combine known ideas without being a new discovery. The #218 ERNIE calibration case exposes this distinction.

## Proposed solution

Add a separate, provenance-bound historical novelty receipt. Classify atomic facets as already documented, known components/new relation, no match in the explicitly covered scope, or indeterminate. Preserve exact source/search receipts and visibility. Add deterministic normalized exact-claim matching as a baseline. Keep the report separate from proposals, truth and canonical memory.

The first implementation validates operator-assisted assessments only. It does not add an LLM judge, private Session Search reader, unattended access, schedule, or external private-data egress.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract — scoped historical novelty assessment and deterministic-first baseline.
  - Depends on (added): default:intake/session-search-boundary

- default:intake/session-search-boundary — no normative change; included as an authority dependency.

## Impact

Portable pure-core schema and deterministic helper. No provider, runtime, persistence, source-reader, permission, or canonical-memory changes.
