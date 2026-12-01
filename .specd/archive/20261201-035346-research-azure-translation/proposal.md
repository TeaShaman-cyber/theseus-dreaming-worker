# Proposal: research-azure-translation

## Motivation

#166: Clef-flash had three false decisive Russian outcomes and none in English. User proposes the existing Azure Translator as a preprocessing control.

## Current behaviour

Previous Session Search translation experiments are not decision-model evidence. Existing bilingual fixture and Clef comparison have no machine translation arm.

## Proposed solution

Compare Russian, Azure English and authored English texts on matched cases with the same model and joint questions.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Bounded research calls and receipts; no production translation stage, private history, paid overage or authority change.

## Technical context

#166, #175, Session Search #120/#182. Existing Azure F0 and Cloudflare proxy.

## Open questions

Translation fidelity and decision accuracy, latency and actual cost.
