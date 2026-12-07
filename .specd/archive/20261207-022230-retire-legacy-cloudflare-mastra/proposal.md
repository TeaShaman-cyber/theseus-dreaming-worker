# Proposal: retire-legacy-cloudflare-mastra

## Motivation

Owner clarification (#223, #225): clean the repository now, integrate observability on the existing Vercel Preview later. #134 established Vercel/Neon/direct OpenRouter as the active public research path. The retired Cloudflare Mastra synthetic canary is not that path.

## Current behaviour

Legacy Cloudflare entrypoint and build scripts still pull Mastra/AI SDK/Cloudflare build dependencies. Historic Grafana/Langfuse integration was accepted on the old surface; Vercel has not exported these traces yet.

## Proposed solution

Remove the obsolete synthetic canary and its build/DDL exporter, Mastra-dependent packages and tests of removed adapters. Keep portable Cloudflare public-baseline composition, durable ledger, native Pilot1/Pilot2 and Vercel source intact. Retain pure observability config, redaction and correlation helpers/tests without exporter wiring. Canonical build must exercise the actual Vercel bundle. Defer native Vercel telemetry to #225, retain its policy and history; no claim of telemetry acceptance. No live cloud resource deletion or deployment.

## Specs affected

### New specs

None.

### Modified specs

- `default:worker/core-contract`: portable execution requirements unchanged.
  - Depends on (added): none

## Impact

Retired source/build surface, dependencies, tests specific to retired framework, current QA and docs. No ledger, model or Vercel runtime behavior changes.

## Technical context

Existing source-controlled Vercel builder and standalone HTTP regression; existing pure config checks; Git preserves previous canary and historical schema generator. Existing accepted Cloudflare resources remain untouched.

## Open questions

Native Vercel observability implementation and acceptance are deferred to #225.
