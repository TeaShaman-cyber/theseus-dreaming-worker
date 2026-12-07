# Proposal: vercel-grafana-probe

## Motivation

#225: restore operational traces directly from protected Vercel Preview to the existing Grafana Cloud stack. Owner configured Preview-only OTLP endpoint, instance ID and write token. Authentication and ingestion are not yet established.

## Current behaviour

The Vercel handler has no exporter. Historical Mastra telemetry is retired. Existing readiness checks are configuration-only.

## Proposed solution

Implement an explicitly operator-approved synthetic trace probe on the existing Preview-only POST handler, with no ledger, provider or private-data access. Use official OpenTelemetry SDK span creation and protobuf serializer, one bounded HTTPS POST to the exact configured Grafana gateway, no redirects or retries. Return locally generated trace identity and honest delivery classification; independently verify backend receipt during a separate Preview acceptance. Existing actions remain unchanged.

## Specs affected

### New specs

None.

### Modified specs

- `default:worker/core-contract`: existing bounded egress, typed failure and state-evidence requirements unchanged.
  - Depends on (added): none

## Impact

New synthetic acceptance seam and isolated exporter; pinned OpenTelemetry dependencies; no changes to inference or ledger. No live deployment in source acceptance.

## Technical context

Grafana Cloud documents binary OTLP/HTTP at /otlp/v1/traces. Vercel bundle has a 300-second limit; explicit bounded awaited export avoids relying on background flush. The owner-configured endpoint is https://otlp-gateway-prod-eu-west-2.grafana.net/otlp.

## Open questions

Live token validity, ingestion and readback remain unverified. Actual research-operation instrumentation and Langfuse are subsequent #225 slices.
