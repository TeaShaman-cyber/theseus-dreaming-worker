# Design: vercel-langfuse-probe

## Affected areas

- `src/runtime/grafana-trace.ts` — reuse bounded OTLP transport; one immutable synthetic packet with independent receipts for configured gateways.
- `src/runtime/vercel-pilot.ts` — explicit optional boolean Langfuse consent on synthetic probe only.

## Approach

Validate fixed EU origin and project-key shape, do not accept caller endpoint, key or payload. Only Preview POST with operatorApproved true and langfuseApproved true selects the two-sink probe. Missing or false preserves existing Grafana-only behavior. Separate gateway headers; no credential in serialized span or receipt. Send identical span bytes concurrently, at most one POST per configured backend, each bounded by existing timeout/response cap. Each backend independently classifies config invalid, HTTP rejection, partial or unknown. No model calls, ledger access, private scope, actual generation payload or changes to auth. Independent readback required; HTTP acknowledgement alone is not delivery verification.

## Testing

Red-green dual probe, both exact endpoints and auth headers, byte-identical trace and span identity, explicit opt-in, invalid config, independent rejection/transport failure, legacy response compatibility. Canonical and mutation QA. Live independent readback after candidate review.
