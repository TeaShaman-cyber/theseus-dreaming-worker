# Cloudflare target runtime readiness and pre-operational acceptance

> Environment terminology: the current Cloudflare/Neon resources are a development/test environment. Cloudflare's technical deployment mode named `production` does not mean the Theseus project is a real production service.

Issue: #23. Architecture authority: TeaShaman-cyber/theseus-research#127.

This repository has two deliberately different runtime surfaces:

- `src/mastra/index.ts` is the **exe.dev development/Builder surface**. It keeps Editor, workspace, local LibSQL and the exe.dev model gateway.
- `src/runtime/cloudflare-worker.ts` is the **Cloudflare target-runtime candidate**. It constructs Pilot 1 directly from Git-owned configuration and does not depend on Editor/Stored Agent state or the exe.dev gateway.

Current lifecycle status is **pre-operational acceptance**. A Cloudflare version, technical deployment, or bounded acceptance canary does not mean that Dreaming Worker is in production or has been introduced into operation. Go-live / introduction into operation remains a later explicit promotion boundary.

## Cloudflare runtime contract

The Worker uses:

```text
Cloudflare Worker
  -> Hono / Mastra HTTP adapter
  -> Git-defined Pilot 1 Agent
  -> OpenAI-compatible model endpoint from Worker bindings
  -> @mastra/pg
  -> Hyperdrive
  -> issue-owned Neon/Postgres boundary
```

The runtime storage plan is fixed to schema `dw_issue23` and sets `disableInit: true`.
The Worker runtime therefore does **not** create or alter Postgres schema objects on first request.

Cloudflare request lifecycle is also part of the storage contract:

- each Worker invocation constructs a fresh Mastra/Postgres runtime; no `pg.Pool` is cached across requests;
- Hyperdrive owns the reusable origin-side connection pool, while Worker-side database clients remain invocation-scoped;
- observability `flush()` is registered with `ExecutionContext.waitUntil()` and is delayed until a streaming response completes (or is cancelled/errors), so Postgres/Grafana/Langfuse exporters are not abandoned when the response returns;
- request-handler failures also schedule an observability flush before propagating the original error.

Mastra DDL is exported deterministically with:

```bash
npm run cloudflare:schema
```

The schema name is intentionally short. A longer initial name caused generated Postgres index names to exceed PostgreSQL's 63-character identifier limit during `@mastra/pg exportSchemas()`; the regression is covered by tests.

## Neon boundary

Session Search Neon experience is a required preflight for this runtime.

Do not reuse:

- any project in the dedicated `Theseus Session Search` Neon organization;
- `theseus-research-dev-sandbox` public schema, `memory_probe_owner`, or its existing `theseus_memory_*` tables.

Before a Hyperdrive binding is provisioned, Issue #23 must record an issue-owned Neon boundary and independently verify its runtime role as at least:

```text
NOSUPERUSER
NOCREATEDB
NOCREATEROLE
NOINHERIT
```

The runtime role should receive only the privileges required for the issue-owned schema. Schema/bootstrap DDL is an owner-capability operation and remains separate from runtime credentials.

A Neon control-plane API key is never a Worker database credential.

## Bindings

`cloudflare.config.ts` declares the binding names but contains no secret values.

Resource/text configuration:

- `HYPERDRIVE`
- `MODEL_BASE_URL`
- `OTEL_EXPORTER_OTLP_ENDPOINT`
- `OTEL_EXPORTER_OTLP_PROTOCOL`
- `LANGFUSE_BASE_URL`
- `THESEUS_ENVIRONMENT`
- `THESEUS_RELEASE`

Secret bindings:

- `MODEL_API_KEY`
- `OTEL_EXPORTER_OTLP_HEADERS`
- `LANGFUSE_PUBLIC_KEY`
- `LANGFUSE_SECRET_KEY`

The Worker has no `NEON_API_KEY` binding.

## Reproducible readiness checks

The normal Cloudflare build gate is:

```bash
npm run cloudflare:check
```

It performs:

1. `cf build`;
2. a compact non-secret `theseus.dreaming-worker.cloudflare-readiness.v1` receipt;
3. `cf deploy --prebuilt --mode production --dry-run --no-provision`.

The dry run sends no deployment API request and cannot provision missing resources.

Before issue-owned resources are configured the receipt reports `BUILD_READY`. Once the versioned Hyperdrive/non-secret production endpoints are present, the receipt may report `DEPLOY_CONFIG_READY` while secret values remain explicitly `DECLARED_VALUES_UNVERIFIED` until a deployment-time secret provisioning/readback step. A strict check is available after real resource configuration:

```bash
node tools/dev/cloudflare-readiness.mjs --require-configured
```

It exits non-zero until the Hyperdrive ID, model endpoint, OTLP endpoint and release label are configured. Secret bindings are reported only as declared/unverified; values are never printed.

Startup profiling is a separate acceptance check:

```bash
npm run cloudflare:startup-check
```

The first Issue #23 local profile produced about 30.3 MiB uncompressed Build Output and about 503 ms active startup time. Current Cloudflare limits are 64 MiB uncompressed and 1 second startup. This local profile is a readiness signal only, not proof of Cloudflare production startup behavior.

## Promotion boundary

Before any go-live / introduction into operation, require all of the following current evidence:

1. issue-owned Neon boundary and least-privilege SQL role readback;
2. Hyperdrive created against that exact runtime role/database boundary;
3. real model/observability bindings configured without values entering Git or issue comments;
4. readiness receipt `DEPLOY_CONFIG_READY`;
5. canonical repository QA and exact-head review gates;
6. explicit current authorization for go-live / introduction into operation;
7. post-deploy health plus synthetic Pilot 1 receipt/Grafana/Langfuse correlation readback.

Until then the terminal state is pre-operational readiness/acceptance only, not production and not introduced into operation.

## Target-runtime Pilot 1 HTTP boundary

The target-runtime Worker does not expose the raw Mastra /api/* surface to
external callers. Those routes are guarded by a per-runtime internal capability
used only by the Worker itself.

The bounded acceptance surface is:

POST /__theseus/pilot1/synthetic

It accepts no caller-provided evidence or task. The route always runs the
checked-in fixtures/pilot1-timeout.json fixture through the deterministic
runPilot1 outer runner, invokes the internal Mastra Agent with the established
external-safe tracing envelope, reads the resulting Mastra trace witness, and
returns the canonical theseus.dreaming-worker.pilot1-receipt.v1 result.

This endpoint is an acceptance canary, not a general inference API. Public
workers.dev routing should remain disabled outside a bounded acceptance
window until a separately reviewed invocation/authentication surface exists.

## Public single-perspective baseline (#134)

The portable public admission and readback functions now live in
`src/dreaming/public-packet.ts`. The accepted operator CLI reuses them
without changing existing work or packet identities.

`src/runtime/cloudflare-public-baseline.ts` composes exact reviewed
public candidate admission with the existing Postgres journal through a
Hyperdrive connection string. A trusted preview runtime must supply an
independently authorized free-model adapter; no request-controlled model
configuration, new binding authority, or public HTTP route is introduced
by this module.

For a new public work the baseline may make **one** inference attempt.
A validated first perspective returns BASELINE_VALIDATED and a
readback report with PARTIAL paired-completion status. A known failure
returns BASELINE_FAILED; an unknown outcome blocks replay. Another
baseline invocation cannot dispatch on work with an existing START.
The existing independent paired runner may later complete the missing
perspective on the same work identity; it retains the first result.
No source checkpoint advances on single-pass success. The original
paired source-batch acknowledgement and canonical promotion contracts
are unchanged. Existing attempt journal and completion store remain
authoritative; no schema migration.

2026-12-05 verification: the cloud composition (executed in Node, NOT
on an edge Worker) read the actual Neon public pilot work
sha256:e89d3fd1c20efa8038db94ec5d47284bc5e606843699e33bf6d7f62882a7ddba
and returned the identical prior discussion report, PARTIAL, one
validated perspective, zero calls, no writes. The composition bundled
offline with esbuild's workerd conditions. The existing Cloudflare
deployment and disabled public routing were not modified. Live edge
inference remains unverified: the earlier preview receipt requires an
independently entitled preview model binding, and the current Cloudflare
billing read returned HTTP 403. No production secret is copied and no
paid runtime is authorized by this change.

## Node transport selection and failure attribution (#134)

2026-12-05, following the Vercel public pilot: the portable inference
adapter uses Node's built-in fetch (Node 22.23.5, Undici 6.29.1 in the
development comparison). OpenRouter authentication and network reachability
from Vercel are verified; one direct ERNIE request returned 429 after 353 ms.
The old adapter discarded the failure body, so the exact limit source is
unknown. Do not infer this was the same upstream refusal observed earlier
in Model Usage Lab or Observatory.

Evaluated the official OpenRouter SDK (source 91d04aef, version 1.5.183),
OpenAI Node SDK, OpenRouter AI SDK provider, Got, and Undici/OTel
diagnostics. Source links:
https://github.com/OpenRouterTeam/typescript-sdk
https://github.com/openai/openai-node
https://github.com/OpenRouterTeam/ai-sdk-provider
https://github.com/sindresorhus/got
https://github.com/nodejs/undici/blob/main/docs/docs/api/DiagnosticsChannel.md
https://www.npmjs.com/package/@opentelemetry/instrumentation-undici

Independent Haiku 5.5 consultation favored existing Undici transport,
typed failure attribution, explicit deadlines and no hidden retries;
the response was truncated at its output limit. The actual loopback
comparison used the already installed transitive OpenAI SDK 7.62.0
with maxRetries=0 and the existing native-fetch adapter. Each made one
POST per scenario. The SDK preserved a synthetic 429 limit_source while
the old adapter did not. For a cleanly closed incomplete SSE stream
without finish_reason or DONE, the SDK iterator ended normally; the
existing adapter rejected it as STREAM_ERROR. This is a behavioral
comparison, not a throughput or provider availability benchmark.
No external inference was used for the comparison.

Decision: keep ready native Undici transport, not another full SDK.
Preserve existing bounded work and completion rules. On HTTP failures
read at most 16 KiB within the existing request deadline, retain only
structured allowlisted limit source, provider label, numeric error code,
request ID and rate reset; no raw messages or upstream data in telemetry.
Refuse HTTP redirects rather than silently dispatch another POST.
Recognize explicit JSON/SSE error envelopes (including 429 inside HTTP
200) without treating preceding partial content as a valid artifact.
The provider evidence callback now carries diagnostics; no existing
journal schema, retry policy, or model eligibility changes. Request
correlation, latency, HTTP status and existing Retry-After are retained.
The existing provider-wide conservative cooldown on 429 without
Retry-After is unchanged (shared cooldown propagation only applies to
source-bound journals). Source-aware scheduling, persistent diagnostic
projection and OTel/Undici phase instrumentation are separate follow-ups;
do not infer them from this patch. No new dependency or cloud resource.

Review correction: an error code inside a response body is diagnostic
only. A body-level 429 in an HTTP 200 envelope is a failed response
(`MALFORMED_RESPONSE`), not an HTTP rate-limit signal. Preserve the
previous cooldown authority: only an actual HTTP 429 supplies the
adapter's operational Retry-After hint. Non-429 response diagnostics do
not create new retry authority. This deliberately does not implement a
new source-aware cooldown policy.

### Substantive Vercel research budget (#134)

The accepted transport succeeded on a new eight-excerpt, four-repository
packet: ERNIE free / Baidu HTTP200, 42.4s, 3635 input tokens, 8192
output tokens including 7136 reasoning. The research baseline failed
OUTPUT_BUDGET_EXHAUSTED; no validated hypothesis, independent readback
identical, no second dispatch. Transport response is not a validated
artifact. The failure is not evidence of a network outage.

The catalog advertises reasoning and reasoning_effort for this model.
Expose an opt-in reasoningEffort hint on the existing adapter, serialized
as reasoning.effort per OpenRouter API documentation
(https://openrouter.ai/docs/api/api-reference/chat/send-chat-completion-request).
This is not an independent hard token limit and provider behavior is
unverified until a live accepted test. Keep max_tokens and default
requests unchanged. Next experiment should qualify current model support
and evaluate the effective reasoning/output split on independent research
work. Do not reset prior admitted work or enable paid fallback.
