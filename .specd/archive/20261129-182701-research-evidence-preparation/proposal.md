# Proposal: research-evidence-preparation

## Motivation

Issue #97's synthetic comparison shows that known structured evidence can reduce inference work. PR #137 review found omitted native lifecycle and insufficient execution-source custody.

## Current behaviour

The existing research-only pilot compares raw and prepared inputs on eight manually labeled synthetic snapshots. Four are fully decidable by the deterministic baseline and four retain semantic work. The archive was produced before this native change; its original execution is not retroactively certified by this lifecycle.

## Proposed solution

Complete the corrective requirement-linked review and constrain future pilot execution to a clean checkout. Keep the experiment advisory and separate from runtime acceptance. Retain historical receipts and their limitations; do not rerun paid inference or alter the frozen experiment.

## Specs affected

### New specs

None.

### Modified specs

- `default:worker/core-contract`: no normative change; verify research against existing deterministic sufficiency and provenance requirements.
  - Depends on (added): none

## Impact

Research-only preparation, pilot, tests, documentation and source-custody check. No production code, data source, authority, storage, provider or budget change.

## Technical context

Maintainer approved this experiment under #97 comment 7259879493. Sequential single-atom inference #136 increased tokens. Prepared batching #137 observed 3596 versus 1299 tokens with 24/24 exact state/ref pairs in both arms. This is a small designed fixture, not a measured production saving. The review P1/P2 on head 6377284 calls for native lifecycle and execution provenance.

## Open questions

None for this corrective research-only change. Real source authentication, generalization and production integration remain unapproved future work.
