# Design: vercel-grafana-readback

## Affected areas

- `src/runtime/grafana-trace.ts` — reuse bounded protobuf transport for one public readback span; retain known HTTP rejection on cleanup failure.
- `src/runtime/vercel-pilot.ts` — optional traceApproved boolean on validated public readback; operation timing and separate trace receipt headers.

## Approach

Readback remains the same validated public-store and verified journal operation. Capture start time before any storage work. A true traceApproved opts in to one span after actual readback, including fixed action/scope, status, zero model calls, version and actual duration. No caller-supplied digest, payload or errors exported. Unapproved, malformed, non-Preview and other actions do not gain any egress. Export outcomes are separate headers and never change response status or JSON; errors retain original application classification. No new model work or writes. Reuse existing SDK and exactly one bounded POST, no retries. HTTP rejection survives cancellation failure. No live operations during source tests.

## Testing

Regression: exact legacy body/status, scope gate, actual span wire and duration, readback success/missing/unknown/thrown errors, transport failure isolation, rejection cancellation. Existing canonical QA and mutation contours. Independently validate a real protected public readback in subsequent Preview acceptance.
