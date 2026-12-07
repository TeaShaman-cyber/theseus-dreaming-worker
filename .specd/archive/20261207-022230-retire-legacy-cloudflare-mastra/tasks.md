# Tasks: retire-legacy-cloudflare-mastra

## 1. Remove obsolete runtime

- [x] 1.1 Retire framework-dependent source and verify portable runtime/telemetry policy.
      src/runtime/cloudflare-worker.ts, src/runtime/observability-config.ts, package.json, pnpm-lock.yaml, tools/ci/build-check — no legacy launch; real Vercel bundle and native policy tests.
      Approach: regression red/green, frozen install, full canonical QA.
      (Req: Runtime, persistence, and authority remain separable)
