# Proposal: research-duckdb-evidence-workspace

## Motivation

#158, Model Usage Lab #30 at 1e58d1d4b81280df6aa718d63278acbef4a85228. A preselected SQL excerpt reduced input from 1647 to 265 tokens in one correct pair. Adaptive retrieval and counterevidence recall remain untested.

## Current behaviour

#97 uses bounded evidence and deterministic eligibility; #155/#157 found weak small-model binding. The production worker is not an autonomous search agent.

## Proposed solution

Compare full, complete scoped selection and model-selected bounded atom lookups on six newly authored typed synthetic snapshots. First-row-only is an explicit lossy negative control. Independent manual gold, deterministic eligibility/coverage oracle, fixed parameterized SQL, no arbitrary model SQL. Record provisional verdict separately from a fail-closed witness check.

## Specs affected

### New specs

None.

### Modified specs

- default:worker/core-contract: no normative change; research witness only.
  - Depends on (added): none

## Impact

Research harness, fixtures, isolated DuckDB dependency and opt-in hosted CPU experiment. No production query interface, database, new permission or policy.

## Technical context

#158. Typed evidence is deliberately sufficient for deterministic solution; the model experiment tests retrieval policy/interface and cost, not a justification for a new production inference stage. No private history, paid API, weight persistence or external release.

## Open questions

Whether adaptive lookup improves quality or total token use relative to complete deterministic selection.
