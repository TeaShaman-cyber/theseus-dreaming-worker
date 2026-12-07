# Proposal: preview-build-archive-coverage

## Motivation

Exact-head Codex P1 on #222 identified three executable paths missing from the archived design. The existing SpecD diff gate also excludes all three paths.

## Current behaviour

Local Preview implementation is tracked and the isolated bundle handles a real HTTP POST. The separate live acceptance change remains implementing. A green local gate currently fails to require coverage of the entrypoint, bundler and deployment configuration.

## Proposed solution

Extend deterministic path coverage and archive the already implemented local executable boundary with explicit exact paths. Preserve existing specification semantics and leave live acceptance open. This no-op delta overlaps the live change only in spec identity; it does not change its requirements or verification deltas.

## Specs affected

### New specs

None.

### Modified specs

- `default:worker/public-preview-runtime`: no requirement change.
  - Depends on (added): none

## Impact

Three exact deployment paths and their deterministic coverage gate; no runtime behavior change.

## Technical context

Existing #222 source and bundle test, existing SpecD gate, exact-head Codex P1. No deployment or inference.

## Open questions

None for local coverage. Hosted review and live acceptance remain separate.
