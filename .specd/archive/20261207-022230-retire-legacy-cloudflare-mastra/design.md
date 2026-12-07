# Design: retire-legacy-cloudflare-mastra

## Affected areas

- `src/runtime/cloudflare-worker.ts` — retire obsolete dependency or retain framework-free policy.
- `src/runtime/cloudflare-pilot1-boundary.ts` — retire obsolete dependency or retain framework-free policy.
- `src/runtime/cloudflare-runtime.ts` — retire obsolete dependency or retain framework-free policy.
- `src/runtime/pilot1-agent.ts` — retire obsolete dependency or retain framework-free policy.
- `src/mastra/observability-routing.ts` — retire obsolete dependency or retain framework-free policy.
- `src/mastra/pilot1-tracing.ts` — retire obsolete dependency or retain framework-free policy.
- `src/mastra/gateways/provider-config.ts` — retire obsolete dependency or retain framework-free policy.
- `src/runtime/observability-config.ts` — retire obsolete dependency or retain framework-free policy.
- `src/runtime/pilot1-correlation.ts` — retire obsolete dependency or retain framework-free policy.
- `tools/cloudflare/export-postgres-schema.mjs` — retire obsolete dependency or retain framework-free policy.
- `cloudflare.config.ts` — retire obsolete dependency or retain framework-free policy.
- `vite.config.ts` — retire obsolete dependency or retain framework-free policy.
- `package.json` — retire obsolete dependency or retain framework-free policy.
- `pnpm-lock.yaml` — retire obsolete dependency or retain framework-free policy.
- `pnpm-workspace.yaml` — retire obsolete dependency or retain framework-free policy.

## Approach

Remove only the obsolete Cloudflare synthetic canary entrypoint, configuration, deployment/check CLI and old Mastra schema generator. The portable public baseline and ledger remain. Preserve the existing pure telemetry configuration, scope selector, redaction and correlation checks without exporter constructors. Mark readiness configuration-only, OBS-01 partially evidenced, and keep historical acceptance source reachable by Git. Remove legacy gateway parser and its tests only after checking no active consumer. Replace the canonical build gate with the existing standalone Vercel HTTP test (no deployment and no mutation of the linked output). Preserve all other QA and mutation shards; move the observability shard to surviving pure helpers. Remove unused dependencies with exact frozen install, no version upgrades. #225 owns integration and live acceptance.

## Testing

Regression requires no direct Mastra dependencies or old canary launch script, actual Vercel build/HTTP, existing public baseline and native runner tests, retained telemetry policy tests, full QA and SpecD; no external model or database calls beyond synthetic test fixtures.
