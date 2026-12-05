# Proposal: cloud-public-baseline

## Motivation

#134 and #23, following independent Sonnet architecture critique.
A valid first perspective is already valuable to discuss. Requiring the
second perspective before a public pilot can return useful work makes
provider availability a prerequisite for progress. The accepted two-pass
completion and source-batch acknowledgement contract must not be weakened.

## Proposed solution

Add an explicit one-attempt public baseline using the existing canonical
work identity, journal, validators and readback. Make public admission and
readback portable, and compose them with the existing Hyperdrive storage
boundary for a bounded Cloudflare preview.

## Specs affected

### New specs

None.

### Modified specs

- `default:worker/core-contract`: existing one-or-more independent passes,
  derived-only proposals, cost boundaries; no normative change.
  - Depends on (added): none

## Impact

No new database, schema, source acknowledgement, private reader, scheduler,
public production endpoint, deployment, or model entitlement.
