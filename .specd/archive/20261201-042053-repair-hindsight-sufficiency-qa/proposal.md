# Proposal: repair-hindsight-sufficiency-qa

## Motivation

#174 Codex P1 requests exact file coverage; Sonar duplication gate failed at 6.2%.

## Current behaviour

The original archived design omits a workflow path and uses directory shorthand. Two CPU diagnostics duplicate receipt validation and CLI exit logic.

## Proposed solution

Preserve the historical archive and add a fresh validated exact-file coverage witness; share the receipt verifier and CLI without changing either protocol or original results.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change.
  - Depends on (added): none

## Impact

Research code and workflow trace only; no model calls or production changes.

## Technical context

#166, #174, Sonar duplicate blocks in hindsight_sufficiency.py and hindsight_decision_probe.py. Original native archive is retained as historical evidence.

## Open questions

Remote exact-head QA and review.
