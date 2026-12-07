# Proposal: observable-model-transport

## Motivation

#134: direct Vercel OpenRouter returned 429 in 353ms. Existing
native transport discards failure attribution. SDK comparison and
Haiku critique favor the existing native Undici transport rather
than duplicating the journal's retry and completion policy.

## Proposed solution

Preserve bounded allowlisted error metadata, request ID and response
timing, reject redirects, detect explicit SSE provider errors. No
hidden retry, new dependencies or change to work identity.

## Specs affected

### New specs

None.

### Modified specs

- `default:worker/core-contract`: existing cost and failure boundaries; no normative change.
  - Depends on (added): none

## Impact

Transport evidence only; no schema change, new route or deployment.
