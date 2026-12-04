# Design: real CI event review

## Approach

Reuse Pilot2 unchanged. Fixed public GitHub job, exact workflow revisions, one reviewer comment and exact corrective commit. Retain verbatim source excerpts with source locator, full source digest, and line/span or field identity. Separate deterministic observations from reviewer interpretations. Each evidence text carries its own digest. No whole log, private information, model-generated facts or acceptance authority. Ask each independent pass for at most two concise proposals: identify a residual assumption or untested risk and a concrete verification/falsifier; no redundant fact summary. Preserve exact proposal source references. Operator checks verbatim anchors, relevance, novelty and support; no claim of independent gold. Known diagnosis and repair already done without inference.

Use two distinct configured free model families (Ernie and Nemotron), zero-priced current catalog entries and reported free quota, maximum two calls total, no retry/fallback, bounded 8192 output tokens per route and explicit deadline. Do not equate catalogue prices with actual debit. Original packet, routes and source excerpts frozen before dispatch. Private result retained; sanitize run IDs before Git archive. No new classifier, production routing or persistence authority.

## Affected areas

- `artifacts/acceptance/public-ci-event-review/`
- `docs/native-public-review.md`

## Testing

Exact source excerpt readback and packet hashes; existing Pilot2 proposal parser and provenance replay; operator semantic assessment; SpecD validation. No new runtime or dependency. Existing 593 test result covers unchanged worker.
