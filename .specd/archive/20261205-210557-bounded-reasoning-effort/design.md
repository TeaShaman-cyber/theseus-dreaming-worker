# Design: bounded-reasoning-effort

## Approach

Add an optional low/medium/high reasoningEffort option to shared chat
transport and its inference wrapper. When present, emit the OpenRouter
documented reasoning.effort field. When absent, omit it. Preserve the
existing max_tokens limit. The effort is a provider-specific hint, not
a guaranteed separate hard reasoning budget. Callers qualify supported
model parameters before use. Do not change default inference behavior.

## Affected areas

- `src/dreaming/openai-provider-adapter.ts`
- `test/openai-provider-adapter.test.mjs`
- `docs/cloudflare-runtime.md`

## Testing

Loopback fixtures prove exact request body for explicitly configured
effort and omission on default requests. Full regression suite, typing,
lint and SpecD. No live model call for unaccepted source.
