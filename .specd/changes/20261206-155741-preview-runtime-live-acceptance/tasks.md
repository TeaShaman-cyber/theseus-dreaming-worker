# Tasks: preview-runtime-live-acceptance

## 1. Protected Preview deployment

- [ ] 1.1 Inspect the existing Vercel project and Preview bindings.
      Vercel project semyon-s-nakama: confirm project identity, Preview target, SSO protection and required binding names without reading or disclosing secret values.
      Approach: use the already linked project and existing CLI/connector read surfaces; stop if project identity or protection is ambiguous.
      (Req: Preview-only access boundary)

- [ ] 1.2 Build and deploy the exact committed standalone artifact to Preview.
      .vercel/output, existing Vercel project: build from exact HEAD, deploy prebuilt to Preview only, skip domain assignment.
      Approach: run npm run build:vercel-preview; inspect the function-only Build Output API; use explicit Preview target and --skip-domain; do not create aliases or change environment bindings.
      (Req: Preview-only access boundary)

- [ ] 1.3 Read back deployment identity and protection.
      Existing Vercel deployment record: verify deployment ID, source SHA, target, region, Node runtime, duration and SSO state.
      Approach: independently read deployment/project metadata; do not infer SSO from a successful function request.
      (Req: Preview-only access boundary)

## 2. Live zero-inference acceptance

- [ ] 2.1 Invoke probe and establish existing ledger availability.
      Protected Preview /api/pilot?action=probe: record runtime, source SHA, region, schema, candidate table and expiry.
      Approach: probe first; if table absent or storage unknown, stop without migration, grant, binding change or discovery.
      (Req: Read-only probe; Bounded public discovery)

- [ ] 2.2 Discover and stage one bounded public candidate.
      Protected Preview /api/pilot?action=discover: record digest, request count and source references.
      Approach: use fixed allowlist and historical exclusions; require zero external model calls; do not invoke run.
      (Req: Bounded public discovery; Separation of authority)

- [ ] 2.3 Read back the exact staged digest.
      Protected Preview /api/pilot?action=readback: compare exact candidate bytes, references and verified journal state.
      Approach: pass only the returned digest; require exact equality and zero external model calls.
      (Req: Exact staged readback)

- [ ] 2.4 Record the independent receipt in issue #134.
      GitHub issue #134: deployment ID, source SHA, SSO, probe, table, digest, source references, readback and call counts.
      Approach: exclude secret values and private history; state clearly that no inference or canonical promotion occurred.
      (Req: Separation of authority)
