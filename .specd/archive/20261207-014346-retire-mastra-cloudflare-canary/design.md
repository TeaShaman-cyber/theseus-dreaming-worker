# Design: retire-mastra-cloudflare-canary

## Affected areas

- `src/runtime/cloudflare-worker.ts` — fixed POST route and direct native inference, no embedded server or database initialization.
- `src/runtime/cloudflare-pilot1-boundary.ts` — native fixed fixture composition and correlated receipt.
- `src/runtime/pilot1-agent.ts` — pure validation of Git desired model authority and budgets.
- `src/dreaming/openai-provider-adapter.ts` — optional Git system instructions and temperature; reject unexpected tool calls in JSON and SSE.

## Approach

Route admission before configuration and model access. The only existing synthetic POST route ignores caller data and uses the checked-in fixture. Preserve explicit Git model, temperature, token ceiling and no tools/memory/retries. Use bounded native transport with 90s deadline, no redirects and no fallback. No Mastra storage or API registration. Receipt is CALLER_OBSERVED and transport evidence is returned; external telemetry is not exported by this candidate. Existing binding declarations and historical schema/telemetry tools remain unchanged pending retirement. No live deployment or acceptance.

## Testing

Run real worker handler against loopback stub; verify raw API and other routes unavailable, one fixed request, no private body egress, observed receipt, tool-call rejection and fail-closed invalid config. Exercise existing JSON/SSE adapter and core tests, native SpecD, full build and dry-run.
