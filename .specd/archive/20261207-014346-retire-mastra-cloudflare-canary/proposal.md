# Proposal: retire-mastra-cloudflare-canary

## Motivation

The retired framework still constructs an internal HTTP server, agent, storage and tracing just to run a fixed synthetic canary. #223 requires removal without broadening model access.

## Current behaviour

The fixed POST endpoint invokes Mastra generate and reads a trace. The portable runner and OpenAI transport already exist.

## Proposed solution

Use the native runner and transport, keep fixed fixture and Git-owned prompt/model/output budget, reject all other routes without inference. Fail closed on returned tool calls; no tools are declared or executed. Return deterministic caller-observed receipt and correlated transport evidence. Do not claim independent trace, storage or external exporter acceptance. Retain historical trace/schema tooling pending separate retirement. No live deployment.

## Specs affected

### New specs

None.

### Modified specs

- `default:pilot1/bounded-inference`: existing bounded inference requirements unchanged.
  - Depends on (added): none

## Impact

Only the candidate canary and shared transport optional settings/tool-call rejection; no public baseline, database, live binding or authority changes.

## Technical context

Existing native adapter, fixed fixture, Node loopback test, Cloudflare build/dry-run. Native telemetry replacement requires separate verification.

## Open questions

External Grafana/Langfuse export and independent trace replacement remain unverified; do not activate the canary on this evidence.
