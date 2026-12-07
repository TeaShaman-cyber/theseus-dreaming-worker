# Proposal: vercel-langfuse-probe

## Motivation

#225: direct Grafana synthetic and missing-candidate readback proven. Owner configured dedicated Preview Langfuse project keys. Verify shared trace identity with no inference or research payload.

## Current behaviour

Only Grafana receives the synthetic span. Langfuse is available through the existing independent readback proxy, not the Vercel exporter.

## Proposed solution

Add explicit langfuseApproved=true option to the operator-approved synthetic trace probe. Serialize one fixed synthetic span once; send identical protobuf to both exact allowed gateways with separately scoped Basic authentication, independent bounded outcomes, no retry. Preserve legacy Grafana-only response. Langfuse receives v4 ingestion header. No real model telemetry yet.

## Specs affected

### New specs

None.

### Modified specs

- `default:worker/core-contract`: existing bounded safe egress and advisory evidence requirements unchanged.
  - Depends on (added): none

## Impact

Two runtime files, no new dependencies, storage or inference. Separate PR based on pending #227; no source promotion until its base and gates pass.

## Technical context

Langfuse official OTLP guide https://langfuse.com/integrations/native/opentelemetry/migration-to-v4 specifies /api/public/otel/v1/traces, Basic project keys, and x-langfuse-ingestion-version: 4. Owner-confirmed EU origin https://cloud.langfuse.com.

## Open questions

Live key validity and backend readback not yet established. Real generation instrumentation is subsequent work.
