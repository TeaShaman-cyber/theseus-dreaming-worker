# Tasks: vercel-preview-pilot-route

## 1. Tracked Preview route
- [x] 1.1 Add route factory and POST handler with probe/discover/readback/run actions.
      src/runtime/vercel-pilot.ts, api/pilot.ts, test/vercel-pilot.test.mjs.
      (Req: Preview-only access boundary; Read-only probe; Bounded public discovery; Exact staged readback; Explicit bounded inference)
- [x] 1.2 Restore exact 44 prior exclusions and pin Preview function config.
      config/public-discovery-exclusions.json, vercel.json.
      (Req: Bounded public discovery; Preview-only access boundary)
- [x] 1.3 Document operator API, expiry boundary, deployment and migration stop condition.
      docs/history-public-selection.md.
      (Req: Separation of authority)

- [x] 1.4 Split provider eligibility and action dispatch into bounded helpers; use an HTTPS parsing base and keep runtime complexity within the quality gate.
      src/runtime/vercel-pilot.ts, test/vercel-pilot.test.mjs.
      (Req: Preview-only access boundary; Explicit bounded inference)

## 2. Verification and Preview acceptance
- [x] 2.1 Run focused tests, full JS suite, typecheck, lint, SpecD and reverse trace.
      test/vercel-pilot.test.mjs and repository QA.
      (Req: all)
- [x] 2.2 Build locally to .vercel/output, verify the standalone Build Output API and verify function route, runtime, region and duration.
      Existing Vercel project; no production target.
      (Req: Preview-only access boundary)
- [ ] 2.3 Deploy only to the existing protected Preview and read back deployment identity.
      Existing Vercel project; explicit Preview target and skip-domain.
      (Req: Preview-only access boundary)
- [ ] 2.4 Probe live candidate-table availability; if present, discover, stage, read back and inspect candidate without inference.
      Existing Preview and Neon ledger.
      (Req: Bounded public discovery; Exact staged readback)
