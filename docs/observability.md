# Observability architecture

> Historical Mastra/Cloudflare synthetic-canary instructions below refer to Git main `2d5f7b7` before #223 retirement, not an available launch path. Current research: Vercel Preview (#134). Existing resources, schema data and prior trace evidence are preserved; native Vercel observability is being restored under #225. The retained configuration-only readiness probe does not establish live export.

Theseus Dreaming Worker keeps observability separate from authority.

## Current Preview synthetic acceptance seam (#225)

The protected Preview handler accepts POST `/api/pilot?action=trace-probe`
with the exact JSON body `{"operatorApproved":true}`. It creates a single
synthetic operational span and performs at most one OTLP/HTTP protobuf POST,
awaited with a three-second timeout, no redirects and no retry. It does not
read Neon, call models or export caller data. The Preview-only bindings are
`GRAFANA_OTLP_ENDPOINT`, `GRAFANA_OTLP_INSTANCE_ID`, and the secret
`GRAFANA_OTLP_TOKEN`. Use the owner-confirmed gateway, not the Tempo query ID.
The returned trace ID and export status are diagnostic only. ACKNOWLEDGED
means a valid gateway response, not independent Grafana readback. Missing
configuration, rejection, partial response and uncertain delivery remain
distinct. The direct synthetic transport was independently verified in
Grafana Tempo on 2026-12-07 (trace `7d53975647f1e64c9de9d94e3de777cf`, #225,
PR226). The legacy readiness command below does not verify these bindings.

## Dual-backend synthetic correlation (#225)

On the existing synthetic probe, explicitly add `"langfuseApproved": true`
alongside `"operatorApproved": true` to send the same completed synthetic
OTLP span to both Grafana and Langfuse. Missing or false leaves the existing
Grafana-only behavior and receipt unchanged. Langfuse uses the existing
EU project, exact origin `https://cloud.langfuse.com`, the Preview-only
`LANGFUSE_BASE_URL`, `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY`
bindings, and the v4 OTLP ingestion header. No real generation, research
payload or caller data is included. Each configured sink gets at most one
bounded POST; the shared trace identity and separate delivery outcomes
(`exportStatus`, `langfuseExportStatus`, optional HTTP statuses) do not
establish independent backend readback. Live dual-backend acceptance is
pending. Actual generation instrumentation remains separate.

## Opt-in public readback telemetry (#225)

On the existing POST `/api/pilot?action=readback`, supply the exact staged
digest and optional boolean `traceApproved: true`. Missing or false leaves
the operation untraced; malformed flags and digests fail before storage or
export. The existing public readback uses exactly the same custody and
journal route with zero model calls. The span `public.readback` includes the
actual readback duration, application HTTP status, fixed PUBLICATION_SAFE
operation scope, zero model calls and validated source version. No caller
digest, candidate bytes, report, error messages or private data are exported.
Correlation and delivery diagnostics are separate headers
`x-theseus-trace-id` (when available) and `x-theseus-trace-export`.
The original JSON body and HTTP status are unchanged by telemetry failure.
A known gateway rejection remains HTTP_REJECTED even if cleanup fails.
The readback trace has local wire and failure-isolation witnesses; live
readback trace acceptance, run/discover instrumentation, richer correlation
and Langfuse remain pending.

## Roles (historical)

- **Mastra trace** is the nearest witness for one concrete run. Deterministic Pilot 1 receipts read it back to verify model/tool/memory/workspace activity.
- **Grafana** is the operational plane: traces, latency, errors, provider/runtime behavior, and later service-level metrics/log correlation.
- **Langfuse** is the semantic LLM-development plane: generations, agent/tool spans, token/cost inspection, evaluations, datasets, and experiments.
- **PostHog** remains optional for longer-window product/development analytics. It is not the primary trace store.

## Scope gate

External exporters are never the default.

The default observability config is local Mastra storage only. A request must carry:

```text
requestContext.observabilityScope = external-safe
```

to select the external-safe config.

Pilot 1 emits that selector only after its outer runner has already accepted one of these evidence scopes:

- `SYNTHETIC_FIXTURE`
- `PUBLICATION_SAFE`

Private or unclassified evidence is outside this phase.

## Correlation spine

The external-safe path carries non-sensitive correlation metadata:

- request fingerprint
- evidence fingerprint
- phase
- proposal schema version
- safe evidence scope
- Mastra trace ID remains available from the run response/trace itself

The tracing metadata deliberately does not duplicate task text or evidence text.

## Backend data boundary

Grafana receives OpenTelemetry traces through `@mastra/otel-exporter`. Its per-exporter formatter removes Mastra span `input` and `output` before export, while preserving operational span structure and correlation metadata.

Langfuse receives the normal Mastra LLM trace representation only when both Langfuse credentials are configured and the run selects `external-safe`. This is the backend intended for semantic LLM inspection and evaluation during the current safe-data phase.

Both routes still pass through Mastra's `SensitiveDataFilter`.

## Optional configuration

No external exporter is required for build, boot, Studio, or Pilot 1.

Grafana-compatible OTLP uses the standard OpenTelemetry variables:

```text
OTEL_EXPORTER_OTLP_ENDPOINT
OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf
OTEL_EXPORTER_OTLP_HEADERS
```

Langfuse uses:

```text
LANGFUSE_PUBLIC_KEY
LANGFUSE_SECRET_KEY
LANGFUSE_BASE_URL
```

Optional labels:

```text
THESEUS_ENVIRONMENT
THESEUS_RELEASE
```

When Grafana/OTel is enabled, these map to standard OpenTelemetry resource attributes:

- `THESEUS_ENVIRONMENT` -> `deployment.environment.name`
- `THESEUS_RELEASE` -> `service.version`

Langfuse receives the same values through its exporter `environment` and `release` options. Missing exporter variables leave that exporter disabled; missing optional labels do not disable export.

## Local readiness probe

Use the repo-owned readiness command to classify current runtime configuration without printing endpoint, header, key, environment-label, or release values:

```bash
tools/dev/observability-readiness
```

It reports the fixed observability service name plus only configuration state and the names of present variables. Expected states are:

- `LOCAL_ONLY` — neither external backend is configured;
- `PARTIAL` — at least one external route is incomplete or only one backend is configured;
- `EXTERNAL_READY` — both Grafana/OTel and Langfuse configuration contracts are complete;
- `INVALID` — Grafana/OTel configuration violates the existing exporter contract.

`UNCONFIGURED` and `PARTIAL` are observations, not execution failures: external observability is optional and missing telemetry never overrides the deterministic receipt or local Mastra witness. The command makes no backend calls and does not attach or modify credentials.

## Authority

External telemetry is advisory. A missing Grafana or Langfuse record is never proof that a run did not happen.

Runtime facts used for acceptance remain tied to deterministic receipts and Mastra readback. Git contracts/configuration remain the desired-state authority.

## Current verification

The exe.dev development/acceptance runtime is externally configured without storing real Grafana or Langfuse credentials in the VM. Provider-side exe.dev HTTP proxy integrations hold Basic authentication; the runtime receives only proxy URLs and non-secret Langfuse constructor placeholders. Production remains a separate Cloudflare Workers target.

A synthetic Pilot 1 run was independently read back from the deterministic Mastra receipt, Grafana Tempo, and Langfuse with the same trace ID and matching request/evidence fingerprints. Grafana's OTel export omits span `input` and `output`; Langfuse intentionally retains semantic input/output for the current `SYNTHETIC_FIXTURE` / `PUBLICATION_SAFE` phase, so broader evidence classes remain prohibited on the external-safe route.

A bounded stable-runtime failure canary made both external exporter endpoints unreachable while Pilot 1 still completed `PROPOSED / TRACE_VERIFIED` with one external model call, zero tools, and zero canonical writes. External telemetry is therefore verified as advisory rather than execution authority for the current acceptance surface.
