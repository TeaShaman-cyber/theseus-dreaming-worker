# Design: retire-mastra-pilot1-cli

## Affected areas

- `tools/agent/run-pilot1.mjs` — explicit native provider route, bounded inference and provider receipt.

## Approach

Keep runPilot1 as the authority for scope, admission and proposal validation. Compose createOpenAIChatInference directly, require a route JSON with provider, model, baseURL, maxOutputTokens and timeoutMs, optional apiKeyEnv and json_object responseFormat. Reject unrecognized fields, invalid bounds or missing declared key before any inference. No fallback or automatic route. Return the existing result fields plus providerEvidence. Runtime witness remains CALLER_OBSERVED, never a fabricated TRACE_VERIFIED. No new telemetry exporter or network target is configured by the change.

## Testing

Use a real subprocess and disposable loopback HTTP stub to verify exactly one request, bounded payload, credential handling, receipt correlation, zero-call NO_DATA, rejected scope and invalid route. Run existing core and transport tests, lint, typecheck and SpecD. No real model inference or database changes.
