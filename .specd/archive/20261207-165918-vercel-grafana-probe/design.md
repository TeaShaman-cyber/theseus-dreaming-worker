# Design: vercel-grafana-probe

## Affected areas

- `src/runtime/grafana-trace.ts` — isolated SDK trace creation and bounded OTLP transport.
- `src/runtime/vercel-pilot.ts` — existing Preview-only handler, explicit synthetic probe.
- `package.json` — pinned official OpenTelemetry packages.
- `pnpm-lock.yaml` — exact dependency resolution.

## Approach

Use a per-probe SDK tracer provider and a single ended span containing only fixed operational metadata and a validated Git SHA if available. No caller-supplied attributes, body, request headers, database or provider content, exception messages or secrets in telemetry. No global SDK registration. Use official protobuf serializer and one fetch to the exact HTTPS Grafana OTLP gateway, Basic auth constructed in memory, redirect error, timeout 3 seconds. No transport retry; malformed/partial response and timeout remain honest outcomes. HTTP accepted is not backend verification. Probe requires Preview POST and exact body operatorApproved true; reject before any external side effect otherwise. Existing probe/discover/readback/run contracts remain unchanged. No model or DB work in synthetic probe, no private scope, no new deployment authority. Subsequent instrumentation will reuse the transport and keep semantic data separate.

## Testing

Regression for the handler and exporter, including valid synthetic wire, no-op/denied/invalid config, HTTP/partial/transport failure, redaction by construction, no model/DB calls and actual bundle HTTP. Local receiver only. No live ingestion in source QA.
