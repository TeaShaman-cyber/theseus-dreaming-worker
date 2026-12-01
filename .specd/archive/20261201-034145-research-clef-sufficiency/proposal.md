# Proposal: research-clef-sufficiency

## Motivation

#166: compare Cloudflare typed decision models with Hindsight on the existing bilingual sufficiency fixture.

## Current behaviour

Hindsight joint questions have 21 correct decisive candidates, five false decisive candidates and eight of twelve neutral cases deferred.

## Proposed solution

Use existing Cloudflare REST proxy, same 36 cases and joint questions, changing only model selector.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness.
  - Depends on (added): none

## Impact

Bounded research calls and receipts only. No private data, deployment, paid overage, or authority change.

## Technical context

#166, #174, Typed Decision Lab #41. Hosted model alias is not a pinned weight identity.

## Open questions

API parity, neutral handling, transport latency and calibration.
