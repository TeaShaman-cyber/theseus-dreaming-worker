# Theseus Dreaming Worker

Public implementation workspace for a bounded background dreaming/hypothesis worker. The repository is intentionally public so ordinary GitHub-hosted Actions runners can be used without consuming private-repository compute allowance. Private conversation data, provider credentials, secrets, and generated private evidence must never be committed here.

The durable purpose and authority boundary live in [`contracts/dreaming-worker.yaml`](contracts/dreaming-worker.yaml). Read that contract before changing workflow semantics, provider routing, storage, or authority.

Architecture coordination: `TeaShaman-cyber/theseus-research#127`. Bootstrap implementation: issue #1 in this repository.

## Development surface

The active public research candidate is the protected Vercel Preview (#134), using Neon and direct OpenRouter. The obsolete Mastra Studio/Builder/MCP and Cloudflare synthetic canary source/build path are retired under #223. Existing cloud resources and historical evidence are untouched. The portable Cloudflare public baseline is retained. Grafana/Langfuse restoration on Vercel is tracked by #225; the synthetic Grafana probe is an isolated source-level acceptance seam, not live exporter acceptance.

Run the repo-owned deterministic checks with Node 22:

```sh
npm run check
```

## Model providers

Portable inference uses the existing OpenAI-compatible provider adapter with explicitly selected routes. Provider credentials remain in the authorized runtime and are supplied through environment variable references, not committed to Git. No provider or model is selected by default.

## Pilot 1 native CLI

The single-pass executable no longer requires Mastra Dev or a stored agent. Supply an explicit route JSON alongside the request:

```sh
npm run --silent pilot1 -- fixtures/pilot1-timeout.json /path/to/route.json
```

The route specifies `provider`, `model`, `baseURL`, positive integer `maxOutputTokens` and `timeoutMs`, optionally `apiKeyEnv` and `responseFormat` (`json_object`). Inline credentials are rejected. The existing runner still gates scope and accepted evidence before invoking inference. The result retains the deterministic receipt and adds correlated `providerEvidence`. A direct transport receipt is `CALLER_OBSERVED`, not an independent Mastra trace. No provider call is made for `NO_DATA`.

## Safety boundary

This repository is public by design. Public code is allowed; private evidence is not. Runtime credentials remain in exe.dev/provider integration state, and any future Session Search evidence must stay outside Git unless it is explicitly synthetic or intentionally sanitized for publication.

Bootstrap verification performs model discovery only. It does not send Session Search evidence, make inference calls, promote hypotheses to truth, or write canonical memory/user preferences.

## Pilot 0 dry run

Before any external model is allowed to analyze evidence, the repository has a deterministic dry-run gate.

In plain terms: it checks that each evidence item has a source identity, records exactly what packet was seen, refuses absence claims when coverage/currentness is incomplete, and proves that the dry run made zero external model calls.

Run the synthetic fixture:

```bash
npm run pilot0 -- fixtures/pilot0-partial.json
```

Expected properties of the result:

- `FACT` only describes what the accepted packet itself proves;
- `UNKNOWN` is emitted when incomplete coverage makes stronger claims unsafe;
- `receipt.inputFingerprint` uniquely fingerprints the input packet;
- `receipt.externalModelCalls` is `0`.

Implementation: `src/dreaming/dry-run.ts`.
Tests: `test/dry-run.test.mjs`.


## Pilot 2 bounded live execution

Pilot 2 composes two explicitly configured, model-family-distinct OpenAI-compatible routes over the same synthetic or publication-safe evidence packet. The portable core does not depend on exe.dev, Cloudflare, or another host; provider base URLs and optional runtime credentials are supplied by the caller.

Run the repo-owned CLI with an explicit request fixture and route configuration:

```bash
npm run --silent pilot2 -- fixtures/pilot2-timeout.json /path/to/routes.json
```

The route file supplies `id`, `provider`, `model`, `modelFamily`, `baseURL`, `timeoutMs`, and `maxOutputTokens`; it may also request `responseFormat: "json_object"` and name an `apiKeyEnv` environment variable. Secrets are resolved at runtime and are not emitted in the result.

A bounded two-family acceptance run has reached `COMPLETE` with strict Proposal v1/provenance validation and preserved model divergence. The publication-safe full artifact is stored at `artifacts/acceptance/pilot2-first-complete.json`.

Implementation: `src/dreaming/pilot2-live-composition.ts`.
CLI: `tools/agent/run-pilot2.mjs`.


## Pilot 2 bounded live critique

The critique layer runs exactly one bounded model call over frozen Pilot 2 perspectives. It receives only deterministic `CritiqueInput`, returns a `DERIVED_ONLY` artifact, and cannot add retrieval, tools, memory, canonical writes, or publication authority.

The first synthetic acceptance sequence preserved failure semantics before success:

- attempt 1: the model echoed the JSON Schema itself; deterministic validation returned `CRITIQUE_SCHEMA_INVALID`;
- attempt 2: the provider responded but the body exceeded the explicit deadline; result stayed `TIMEOUT_UNKNOWN_PROVIDER_STATE`;
- attempt 3: Qwen 3.8 27B returned a valid `DERIVED_ONLY` critique with `AGREEMENT` and `UNRESOLVED` relations, accepted only after frozen proposal/evidence reference validation.

Publication-safe receipts are stored at:

- `artifacts/acceptance/pilot2-live-critique-attempt-1-schema-echo.json`;
- `artifacts/acceptance/pilot2-live-critique-attempt-2-timeout.json`;
- `artifacts/acceptance/pilot2-first-live-critique.json`.

Implementation: `src/dreaming/pilot2-critique-live.ts`.
Contract: `specs/pilot2/live-critique/`.

## Checkpoint-aware Pilot 2 (portable synthetic boundary)

`runCheckpointedPilot2` in `src/dreaming/checkpoint-pilot2.ts` composes the
existing bounded runner with deterministic admission. It takes an explicitly
available committed checkpoint (or null), an accepted-source fingerprint and
an analysis version. Stable work identity binds the ordered evidence payload,
coverage, scope and task, not the temporary packet ID. An unavailable checkpoint,
unchanged work or no accepted new evidence causes zero adapter calls.
Incomplete/unknown empty intake remains distinct from NO_DATA.

Both independent passes must succeed with observed normal finish before a
checkpoint candidate is returned. This is not a persisted checkpoint or a
lease: no storage, scheduler, automatic retry, actual Session Search reader
or new data/model authority is introduced. A caller must independently verify
the accepted-source identity, budget, checkpoint read and atomic commit with
single-writer exclusion before using this composition in unattended execution.

## Durable source-batch execution (synthetic only)

The source-specific PostgreSQL adapter now stages immutable metadata-only plans, binds each reservation to its original plan, and acknowledges an exact completed batch using a v2 receipt. The hosted PostgreSQL 18 contract verifies recovery across source generation changes without duplicate inference. The separate Neon project uses PostgreSQL 17; its schema preview is not a live migration. See [ledger contract](docs/ledger-neon.md). Private evidence, autonomous source acquisition and operational deployment remain outside the accepted scope.

## License

Project code is licensed under [Apache License 2.0](LICENSE) (SPDX: Apache-2.0). Third-party components retain their applicable licenses and notices.
