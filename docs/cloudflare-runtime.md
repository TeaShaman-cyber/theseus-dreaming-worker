# Cloudflare target runtime readiness and pre-operational acceptance

> Environment terminology: the current Cloudflare/Neon resources are a development/test environment. Cloudflare's technical deployment mode named `production` does not mean the Theseus project is a real production service.

Issue: #23. Architecture authority: TeaShaman-cyber/theseus-research#127.

The repository formerly had two different runtime surfaces:

- The **exe.dev development/Builder surface** (former `src/mastra/index.ts`) was retired on 2026-12-07 under #223. Do not restart it.
- `src/runtime/cloudflare-worker.ts` is the **Cloudflare target-runtime candidate**. It constructs Pilot 1 directly from Git-owned configuration and does not depend on Editor/Stored Agent state or the exe.dev gateway.

Current lifecycle status is **pre-operational acceptance**. A Cloudflare version, technical deployment, or bounded acceptance canary does not mean that Dreaming Worker is in production or has been introduced into operation. Go-live / introduction into operation remains a later explicit promotion boundary.

## Cloudflare runtime contract

The current candidate uses the fixed synthetic canary directly:

```text
Cloudflare Worker
  -> fixed synthetic POST admission
  -> Git-defined Pilot 1 limits + portable runPilot1
  -> native OpenAI-compatible transport
  -> deterministic receipt + correlated provider evidence
```

This path no longer registers Mastra HTTP routes, constructs a stored agent,
opens a PostgreSQL connection or initializes schemas. It returns
`CALLER_OBSERVED`, not the historical `TRACE_VERIFIED` witness. The existing
Hyperdrive binding and `dw_issue23` schema remain intact for other reviewed
ledger compositions. No schema or live resource was changed.

The Mastra observability/DDL tools are retained temporarily for historical
comparison and pending migration (#223). The native canary does not export
Grafana/Langfuse traces. Independent native trace evidence and authorized
live acceptance are pending; a build receipt is not a go-live authorization.
The generic per-invocation flush helper remains tested but is not used by
this candidate. The historical schema exporter is not a migration command.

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

The native candidate registers no raw Mastra `/api/*` surface. All routes
except the existing fixed `POST /__theseus/pilot1/synthetic` return 404
before reading provider configuration or invoking inference.

The canary uses only `fixtures/pilot1-timeout.json`; caller body content is
not passed to the provider. The Git-defined prompt, model, 1200-token cap
and temperature are retained with a 90-second transport deadline, no tools,
no retries or fallback. Unexpected provider tool-call payloads fail closed.
The response contains the canonical deterministic Pilot 1 receipt plus
transport evidence, with `CALLER_OBSERVED` and no fabricated trace ID.

This remains a pre-operational acceptance canary, not a general inference
API. Public workers.dev routing must remain disabled outside an explicitly
authorized bounded acceptance window. No deployment or live inference was
performed by this change; native observability acceptance remains pending.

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
