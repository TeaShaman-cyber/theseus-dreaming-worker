# Design: vercel-preview-pilot-route

## Affected areas
- `config/public-discovery-exclusions.json`
- `package.json`
- `pnpm-lock.yaml`
- `src/runtime/vercel-pilot.ts`

## Architecture

Keep the API boundary thin. api/pilot.ts exports the default handler from src/runtime/vercel-pilot.ts. The runtime module is independently testable through injected environment, fetch, PostgreSQL client factory, store/discovery/baseline functions, clock and inference factory.

The existing route remains /api/pilot and accepts POST with an action query parameter:
- probe: read-only database/schema and pinned-model eligibility/expiry status.
- discover: strict bounded body with optional additive additionalExcludeRefs; merges them with the versioned 44-root historical list and calls discoverNextPublicCandidate using the existing store. Return digest and source metadata, not candidate bytes. Always report zero model calls.
- readback: strict digest body; read exact staged candidate and call runStoredPublicBaseline without a route. Return exact candidate and journal report.
- run: strict digest plus operatorApproved=true. Call runStoredPublicBaseline, which reads candidate and journal first. Only its never-started path receives a route callback.

The route is Preview-only and POST-only. All responses use JSON and cache-control no-store. Request bodies are UTF-8 JSON objects with a 64 KiB cap and strict allowed keys. Digests are SHA-256 strings; callers cannot supply candidate bytes, repository lists or model routes.

## Inference gate

The route callback checks PILOT_EXPIRES_AT before any OpenRouter request. It then verifies the existing key through /key and the exact pinned model through /models. Eligibility requires one unique baidu/ernie-5.5-flash-preview:free catalog entry, zero values for every pricing field, usable non-management/non-provisioning key and remaining free allowance where reported. It creates exactly one existing OpenAI-compatible ERNIE route. Physical call count increments only inside the actual inference wrapper. The existing runPublicBaselineForDiscussion keeps its readback-first and one-invocation semantics.

Expiry applies to inference, not safe probe/discover/readback operations. A stale or missing expiry returns EXPIRED from run without a key/catalog request or inference. No route configuration is accepted from the request.

## Candidate source exclusions

Store the exact 44 prior discovery roots in config/public-discovery-exclusions.json. They are recovered from the previous deployment's actual compiled source. Caller-supplied additional roots are additive only and validated by the existing public discovery allowlist. No private history reader is introduced.

## Deployment handoff

This change implements and verifies the reproducible local Preview function artifact only. The actual protected Preview deployment and live database/discovery acceptance are a separate follow-up change; they are not claimed complete here.

Use the existing linked Vercel project only. vercel.json selects only api/pilot.ts through @vercel/node and pins the default region to fra1; package.json engines pins the function runtime to Node 22.x. This explicit builds array avoids auto-detecting the repository's Mastra/Vite application and its unrelated dist output.

Build directly with the lock-pinned esbuild 0.28.2 using npm run build:vercel-preview. The standard builder produced unresolved .ts imports in compiled JavaScript. The direct bundle contains the exact API handler, Node 22, fra1 and 300-second function metadata, and no static app. It refuses to overwrite an existing output directory. Verify the actual bundle in an isolated temporary directory without inherited service bindings.

Deploy the verified prebuilt output explicitly to Preview with --skip-domain. Preserve SSO and existing environment bindings. Do not create aliases, new credentials, new environment variables or a new project.

## Live acceptance and stopping conditions

After deployment, use same-project OIDC to call probe. If dw_ledger.public_candidates is absent, stop: the live migration/grant was excluded from this task. If present, call discover, then readback by returned digest, and inspect exact candidate text and source provenance. Do not call run until the user explicitly approves inference and PILOT_EXPIRES_AT is valid in the future. The currently observed expiry is stale.

## Verification

TDD route tests cover preview/method boundary, request parsing, exact 44 exclusions, discovery zero inference, readback without inference, explicit approval, digest validation, expiry before network, zero-price catalog and replay without repeated inference. Existing full JS suite, typecheck, lint, SpecD and Vercel prebuilt build are required.
