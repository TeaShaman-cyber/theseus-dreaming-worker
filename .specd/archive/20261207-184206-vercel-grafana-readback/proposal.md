# Proposal: vercel-grafana-readback

## Motivation

#225: independent live synthetic Grafana acceptance is established by trace 7d53975647f1e64c9de9d94e3de777cf and merged PR226. Instrument a real existing public research readback without enabling inference. CodeRabbit also identified loss of observed HTTP rejection on response cancellation failure.

## Current behaviour

The probe sends one synthetic span. Real readback has no telemetry. A failed cancellation after non-200 response changes a known rejection to unknown.

## Proposed solution

Allow optional boolean traceApproved on existing public readback only. With true and valid digest, measure the operation and export one operational span with fixed public-operation scope, HTTP status, zero model calls and validated source version. No candidate bytes, caller digest, journal contents or error strings in telemetry. Return correlation/export outcome in separate response headers, leaving application body/status unchanged even on telemetry failure. Preserve observed HTTP rejection when cancellation fails.

## Specs affected

### New specs

None.

### Modified specs

- `default:worker/core-contract`: existing bounded egress and evidence requirements unchanged.
  - Depends on (added): none

## Impact

Two runtime files, no new dependencies, permissions, endpoint, inference or database changes. Existing untraced readback remains compatible. Public scope only; no run or discover instrumentation yet.

## Technical context

Reuse verified OTLP protobuf transport and existing Preview SSO. Await bounded 3-second export after readback and before sending response. Start time captured before readback; HTTP outcome reflects application, not exporter. Independent live acceptance remains separate.

## Open questions

Real readback trace readback remains unverified. Run and discovery instrumentation and Langfuse are subsequent slices.
