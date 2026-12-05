# Design: observable-model-transport

## Approach

Use existing Node fetch/Undici and adapter. Capture only structured
failure attribution: known limit_source enum, bounded provider name,
numeric provider error code, allowlisted request ID and reset timestamp.
Read HTTP error body at most 16 KiB, under existing total deadline;
do not log raw bodies, headers, prompts, keys, or upstream raw errors.
If parse fails or exceeds the bound, preserve original HTTP status.
Reject redirects (including 307) to avoid another POST. Detect explicit
SSE error objects before choice processing. Keep existing completion
guards and journal budget, no retry. Failure attribution is diagnostic
evidence, not proof of capacity or identity of an actual generation.
Keep optional fields absent when unavailable.

## Affected areas

- `src/dreaming/openai-provider-adapter.ts`
- `test/openai-provider-adapter.test.mjs`
- `docs/cloudflare-runtime.md`

## Testing

Existing loopback fixture server: compare current Node fetch with
installed OpenAI SDK 7.62.0 maxRetries=0; verify exactly one physical
request, 429 metadata and incomplete SSE guard. Regression tests
for allowlisted attribution, oversized body, redirect refusal and
explicit SSE errors, existing suite and SpecD.
