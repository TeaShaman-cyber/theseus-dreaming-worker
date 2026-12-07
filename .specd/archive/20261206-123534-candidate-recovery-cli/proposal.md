# Proposal: candidate-recovery-cli

## Motivation

A committed public candidate can survive a process interruption before its digest is returned to the operator. Exact candidate custody must remain recoverable without broadening admission or execution authority.

## Current behaviour

The PostgreSQL adapter stores exact digest/bytes pairs and validates direct readback. A bounded read-only listing and operator entry point now reconcile an interrupted return.

## Proposed solution

Expose a bounded, fail-closed, digest-verified list and exact digest read through a read-only operator CLI. Listing does not assert pending/analysed status, admit evidence or invoke models.

## Specs affected

- `default:worker/core-contract`: clarify operator recovery remains separate from analysis and authority.
  - Depends on (added): none

## Impact

Existing PostgreSQL SELECT role and table only. No endpoint, scheduler, new role, schema, service or authority.
