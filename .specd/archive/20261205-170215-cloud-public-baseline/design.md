# Design: cloud-public-baseline

## Approach

Share the existing model-pool selector with an explicit one-slot selection
mode; preserve the paired selector's independent-family semantics.
Use the existing durable runner with an explicit public baseline entry:
at most one invocation, no subsequent baseline dispatch for any existing
START, no paired completion or source acknowledgement by the baseline.
Reuse existing work and packet identities and the four-attempt public
journal policy; a later explicitly chosen independent second perspective
can use the existing paired runner, not rerun the first.

Extract exact public candidate admission and journal readback from the
operator CLI into portable core functions without changing their results.
Cloudflare composition accepts only an exact reviewed public candidate,
an already authorized bounded model adapter and existing Hyperdrive
binding. It returns an independently replayed report including a first
validated hypothesis even when paired completion is absent. Readback
without an adapter performs no dispatch. Keep model entitlement checks at
the trusted runtime adapter; never infer authority from a digest or
binding name. No public endpoint or runtime activation in this change.

## Affected areas

- `src/dreaming/model-pool.ts`
- `src/dreaming/pooled-durable-pilot2.ts`
- `src/dreaming/public-packet.ts`
- `src/runtime/cloudflare-public-baseline.ts`
- `tools/agent/run-history-public-packet.mjs`
- `test/history-public-admission.test.mjs`
- `docs/cloudflare-runtime.md`

## Testing

Regression: one eligible model, one actual callback, durable validated
first perspective; positive-budget repeat zero callbacks; no completion
or acknowledgement; known failure and unknown START remain terminal for
baseline; paired continuation uses the existing first pass. Reject
non-public scope and budgets above one. Verify actual prior public
journal readback with no inference. Cloudflare bundle/readiness without
deployment. A live cloud inference still requires preview-specific
authorized model entitlement; local or bundle checks do not prove it.
