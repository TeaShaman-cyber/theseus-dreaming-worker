# Proposal: research-hosted-refresh-utility

## Motivation

#190 needs a capable downstream generator. Prior #30/#32/#34 transport studies established that arbitrary output budgets, short total timeouts and incomplete SSE can confound model assessment.

## Current behaviour

The Phi-4 research baseline uses a local CPU runtime and a 192-token generation cap. Hosted long reasoning is not qualified by that experiment.

## Proposed solution

Transfer the pinned no-tool transport primitives and model-specific generation settings to a public-only matched hosted experiment. Preserve partial attempts and separate transport, completion, format and content judgments.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Research only, existing exe.dev provider integrations, no production changes.

## Technical context

#190; Model Usage Lab #30/#32/#34, pinned donor 8fdb2d0373ac475c3c01752d7df3e6b42e54280d.

## Open questions

Do the hosted generators complete and produce useful knowledge, and does Clef retain it?
