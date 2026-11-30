# Proposal: research-nli-encoder

## Motivation

#166: Phi4 classification varied considerably across prompts, including loss of all ten contradictions on the public SNLI sample. Test a dedicated three-class encoder rather than another agent or prompt.

## Current behaviour

Four archived Phi4 formulations on the same SNLI sample yield 15–18/30 correct. Two authored comparisons give inconsistent transfer.

## Proposed solution

Compare pinned quantized DeBERTa-v3-xsmall ONNX on the same 30 SNLI and 24 authored pairs. Record raw logits, argmax and deterministic metadata overlay separately.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Research-only files and receipts. No production model stage, paid API, private history or new authority.

## Technical context

#166, #169/#170. The encoder was trained on SNLI and MultiNLI; this repeated diagnostic is not independent training-domain qualification. Deterministic role/scope checks cannot resolve textual inference generally.

## Open questions

Real domain transfer, calibration, quality-equivalent resource costs and source authority remain unknown.
