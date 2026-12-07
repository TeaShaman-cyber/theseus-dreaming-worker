# Design: preview-runtime-live-acceptance

## Non-goals

- No invocation of the `run` action during live acceptance; no inference, retry, or model-budget change.
- No Neon migration, SQL grant, new database role, new binding, credential, service, scheduler, public alias, share link, or SSO bypass.
- No changes to `runStoredPublicBaseline`, the provider adapter, the append-only journal contract, or the worker's core inference semantics.
- No production deployment or claim that Dreaming Worker is an operating production service.
- No rename of the existing `physicalCalls` / `externalModelCalls` response fields in this compatibility-preserving change.

## Affected areas

- `src/runtime/vercel-pilot.ts` — two narrow response-boundary changes in the uncommitted worktree. At PR HEAD `fdc65c0`, `respondToRun()` omits provider evidence for returned `STORAGE_UNKNOWN`, and `handleRun()` has no local catch for a thrown `context.runStored(...)`. The worktree adds provider evidence to the 503 response and a local catch that returns the typed error with digest, both count aliases and observed evidence. No retry, journal change or public signature change.
- `test/vercel-pilot.test.mjs` — 26 new HTTP regression cases (18 at PR HEAD, 44 in the worktree). They cover response/security headers, provider-key/catalog eligibility, expiry, strict request parsing and bounds, digest/exclusion validation, database lifecycle, discovery/readback outcomes, and two post-inference error mappings. The 26 cases extend existing route contracts; they do not imply 26 new product requirements.
- `test/history-public-admission.test.mjs` — two real composition fault tests: outcome append failure followed by unknown final readback; and final readback throwing after successful START/VALIDATED appends.
- `test_py/test_specd_graph_links.py` — update the graph snapshot from 10 to 11 specs. Hosted CI evidence confirms the only Python failure was the stale count.
- `.github/workflows/mutation.yml` — change only the `vercel-pilot` shard timeout from 30 to 60 minutes; preserve the existing 60-minute `ledger-*` rule and 30-minute default for other shards. The previous run instrumented 553 mutants and passed its 391 ms dry run, but produced no receipt before timeout. Sixty minutes is a bounded experiment, not a measured runtime estimate; if it still produces no receipt, split the same mutant set into disjoint shards without dropping coverage.
- `test/qa-contract.test.mjs` — update the workflow contract test to require 60 minutes for ledger and Vercel pilot shards, retaining the 30-minute default.
- `api/pilot.ts` — exact Vercel function entrypoint; it exports the raw-stream handler and remains unchanged.
- `tools/build/build-vercel-preview.mjs` — Build Output API generator; set `shouldAddHelpers: false` because `readJsonObject()` consumes the original IncomingMessage async iterator.
- `vercel.json` — selects only `api/pilot.ts` through `@vercel/node` and the Frankfurt region; unchanged.
- `test/vercel-preview-build.test.mjs` — assert the generated helper setting and send a real JSON POST through an HTTP server backed by the built handler; the strict parser must reject an unexpected field rather than see an empty body.
- Existing resources only: Vercel project `theseus-dreaming-worker-preview`, its protected Preview environment, and Neon `dw_ledger.public_candidates`. Current read-only Vercel project readback confirms SSO enabled for Preview; re-read before acceptance. No resource is created or reconfigured.

The graph's file-level view of `src/runtime/vercel-pilot.ts` is conservatively HIGH because it treats every symbol as changed. The exact changed-symbol view for `handleRun` is MEDIUM. `runStoredPublicBaseline` is HIGH fan-in but is not modified; keep the patch at the response boundary.

Local-only environment note: the cross-worktree `node_modules` projection lacks locked `esbuild@0.28.2`; this is tracked by Cloud Shell #14. Do not install through that symlink. Hosted clean-install QA successfully resolved the lockfile, so #14 is not a prerequisite or task for this Dreaming Worker change. Use managed Node 22 through `theseus-run` for local checks; raw Node 18 cannot load the shared SpecD native cache.

## New constructs

_none_ — the change adds no new exported symbol, type, class, module, route, or service.

## Approach

1. **Preserve evidence without changing journal semantics.** If runDurablePool catches a journal exception and final readback returns STORAGE_UNKNOWN, keep HTTP 503 and add the request-local providerEvidence. If final readback throws, the new handleRun catch returns a typed error with the same digest, invocation-attempt count and evidence. Unknown journal state remains unknown.
2. **Test both real composition paths and both HTTP mappings.** In history-public-admission.test.mjs, test the outcome-append failure and the actual final-readback exception. In vercel-pilot.test.mjs, test returned STORAGE_UNKNOWN and thrown-error mapping through the real route wrapper and a deterministic fake inference adapter. The other 24 HTTP additions cover existing route security and request/response contracts.
3. **Keep three facts separate.** The request-local counter increments immediately before invoking infer; physicalCalls and externalModelCalls are compatibility aliases of that one invocation-attempt count. ProviderCallEvidence records what the adapter observed. Journal status records whether persistence could be verified. None substitutes for another.
4. **Align the spec with observable semantics.** Define the aliases and invocation timing; require evidence preservation on both returned-unknown and thrown-readback paths. Add live Preview scenarios for protected deployment, read-only probe, bounded discovery and exact digest readback.
5. **Complete deterministic QA.** Keep the graph snapshot at 11 specs. Try the 60-minute mutation timeout as a bounded experiment; if no receipt is produced, split the same 553 mutants into disjoint shards. Run canonical QA against the exact PR base SHA.
6. **Build only the tracked Preview artifact.** After the code and QA changes are committed and the exact PR head is green, build the function-only Build Output API artifact. Verify nodejs22.x, fra1, maxDuration 300, output config version 3 and exact source SHA.
7. **Deploy to the existing protected Preview.** Use the existing project, environment preview, prebuilt and skip-domain. Do not use prod, create-if-missing or verify. Do not read environment-variable values or create a protection bypass.
8. **Independently verify deployment and SSO.** Read back deployment ID, source SHA, target, function runtime, region and duration. Read the project's SSO setting independently. Stop before invoking any route if protection or source identity is unknown.
9. **Run only the non-inferential live sequence.** Probe first; if storage exists, run one bounded public discover; read back only the exact returned digest. Require zero inference-adapter invocations (externalModelCalls = 0). Probe may call OpenRouter key/catalog endpoints to report eligibility; discover makes public GitHub API requests. Never invoke run.
10. **Persist a publication-safe receipt** in issue #134 with deployment identity, SSO, probe, table, discovery result/digest, source references, readback equality and inference count. Exclude secrets, environment values and private history.

## Key decisions

- **Preserve at the response boundary, not by changing journal behavior** → `runDurablePool` already converts internal journal failures to `STORAGE_UNKNOWN`; the public HTTP layer must retain any provider evidence already captured when serializing that result. The new `handleRun` catch separately covers an exception escaping final readback. Do not change retry or append semantics.
- **Retain response field names; define them as aliases** → `physicalCalls` and `externalModelCalls` are already populated from the same `RunState.physicalCalls` value on every normal run response. They are two compatibility field names for one invocation-attempt counter, not independent counters. Renaming either field would be a separate API compatibility change.
- **Reuse the existing protected Preview** → the exact tracked artifact is deployed to `theseus-dreaming-worker-preview`; no new project, domain, alias, authentication path, or production target is needed.
- **Use a read-only probe as the storage gate** → a missing table or binding is a stop condition. No live migration or permission expansion is implied.
- **Keep live acceptance at zero inference** → the user's current goal is deployment/custody acceptance. The separately gated `run` action remains untouched.
- **Try a 60-minute mutation timeout before splitting** → the previous 30-minute run produced no receipt after a successful 391 ms dry run. Sixty minutes is a reversible experiment, not a measured runtime estimate; if it still produces no receipt, shard the same complete mutant set.

## Trade-offs

- [Conservative file-level graph impact is HIGH] → the actual edited symbol `handleRun` is MEDIUM and the patch changes no signature. Preserve the narrow one-function diff and retain the high file-level result in the review record rather than hiding it.
- [The counter name can be mistaken for provider-confirmed calls] → document that both response fields mirror one runtime invocation-attempt counter; keep provider evidence and journal state separate.
- [The runner may return STORAGE_UNKNOWN after inference] → include provider evidence in the 503 response while preserving the unknown journal status; do not infer whether the outcome append committed.
- [The final journal readback may itself throw after inference] → return the typed error and any evidence already observed, but do not invent a journal result. A recovery/readback retry is outside this change.
- [Vercel project default Node version is 26.x while the function artifact pins Node 22] → verify the deployed function metadata, not just the project-level default.
- [Vercel's `--verify` can create a protection-bypass secret] → do not use that flag; retain SSO and use an already authenticated Preview session.
- [The mutation shard may still exceed 60 minutes] → if the trial produces no receipt, split by disjoint mutant sets and preserve full coverage.

## Spec impact

### `default:worker/public-preview-runtime`

- Modified requirement: `Explicit bounded inference` defines the response fields as aliases of one invocation-attempt counter and requires provider evidence preservation for both a returned `STORAGE_UNKNOWN` outcome and an exception escaping final readback.
- Direct dependent specs: none found among the 11 current project specs.
- Existing dependencies of this spec remain `default:worker/core-contract`, `default:ledger/postgres-storage`, and `default:pilot1/bounded-inference`; none is modified.
- No dependent-spec requirement needs a delta. The existing evidence/authority, PostgreSQL custody, and Pilot 1 inference contracts remain satisfied.

## Dependency map

```mermaid
flowchart LR
  HTTP["POST /api/pilot"] --> H["createVercelPilotHandler"]
  H --> D["dispatchAction"]
  D --> R["handleRun (MEDIUM)"]
  R --> S["runStoredPublicBaseline (unchanged)"]
  S --> P["runPublicBaselineForDiscussion"]
  P --> DP["runDurablePool / executePerspective"]
  DP --> I["route.infer"]
  I --> A["createOpenAIChatInference"]
  A --> EV["onEvidence → RunState"]
  DP -->|journal exception| U["STORAGE_UNKNOWN"]
  U --> RB["final readback"]
  RB -->|unknown result| S503["503 + digest + counters + provider evidence"]
  RB -->|throws| E["typed outer error + digest + counters + provider evidence"]
  SPEC["worker/public-preview-runtime"] -. depends on .-> CORE["worker/core-contract"]
  SPEC -. depends on .-> PG["ledger/postgres-storage"]
  SPEC -. depends on .-> P1["pilot1/bounded-inference"]
```

```text
┌─────────────────────┐
│ POST /api/pilot     │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ handleRun [MEDIUM]  │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────────────┐
│ runStoredPublicBaseline     │
│ (unchanged; high fan-in)    │
└──────────┬──────────────────┘
           │
           ▼
┌─────────────────────────────┐
│ public composition          │
│ → durable pool               │
│ → executePerspective        │
└──────────┬──────────────────┘
           │
           ▼
┌─────────────────────┐       ┌──────────────────────────┐
│ route.infer         │──────▶│ onEvidence → RunState     │
└──────────┬──────────┘       │ invocation count +       │
           │                  │ provider evidence        │
           │ journal failure  └──────────────────────────┘
           ▼
┌─────────────────────┐
│ STORAGE_UNKNOWN     │
└──────────┬──────────┘
           │ final readback
      ┌────┴────────────────────┐
      │                         │
      ▼                         ▼
┌─────────────────────┐   ┌──────────────────────────┐
│ 503 PUBLIC_HISTORY  │   │ handleRun typed failure  │
│ + digest + aliases  │   │ + digest + aliases       │
│ + provider evidence │   │ + provider evidence      │
└─────────────────────┘   └──────────────────────────┘

┌──────────────────────────┐
│ worker/public-preview    │
│ runtime spec             │
└───────────┬──────────────┘
       ┌────┼─────────────────────────────┐
       ▼    ▼                             ▼
┌──────────────┐  ┌───────────────────┐  ┌──────────────────────┐
│ core-contract│  │ ledger/postgres   │  │ pilot1/bounded-      │
│              │  │ -storage          │  │ inference            │
└──────────────┘  └───────────────────┘  └──────────────────────┘
```

## Migration / Rollback

No database migration, grant, role change, or environment-binding change is required or permitted. Build the function-only artifact and deploy it to the existing Preview with `--skip-domain`. If deployment identity, function metadata, or SSO cannot be verified, do not invoke the route. If the new Preview deployment fails acceptance, stop using its unique deployment URL; leave the previous protected deployment untouched. No production alias or promotion is part of rollback.

## Testing

### Automated

- `theseus-run node --test test/vercel-pilot.test.mjs` — 44-case HTTP route suite (18 at PR HEAD plus 26 in the worktree). Added cases cover route security, provider eligibility, expiry, input validation, exclusions, DB lifecycle and discovery/readback; two specifically test returned-`STORAGE_UNKNOWN` and thrown-error mappings after one inference invocation.
- `theseus-run node --test test/history-public-admission.test.mjs` — two real public-composition fault tests: outcome-append failure followed by unknown readback, and final journal readback throwing after successful appends.
- `theseus-run node --test test/qa-contract.test.mjs` — require the 60-minute timeout for ledger and Vercel pilot shards while preserving the 30-minute default for other shards.
- `theseus-run npm test` — full JavaScript regression suite.
- `theseus-run python3 -m unittest discover -s test_py -p 'test_*.py'` — review-gate and graph tests; the graph positive snapshot must report 11 specs.
- `theseus-run npm run lint`, `theseus-run npm run typecheck`, `theseus-run npm run build:check`, and `theseus-run npm run cloudflare:check`.
- `theseus-run npm run mutation -- vercel-pilot` — full 553-mutant shard; try the 60-minute job timeout and retain its receipt. A cancellation/timeout is not a pass.
- `SPECD_DIFF_BASE=$(gh pr view 222 -R TeaShaman-cyber/theseus-dreaming-worker --json baseRefOid --jq .baseRefOid) theseus-run ./tools/dev/check` — canonical repository QA, including `tools/dev/specd-check`, graph health, JS/Python tests, lint, typecheck, build checks, goal contract, reverse trace, shell syntax and whitespace.
- `theseus-run node --test test/vercel-preview-build.test.mjs` — verify `shouldAddHelpers: false` and a JSON POST through a real HTTP server backed by the built handler; the strict body parser must return `PILOT_BODY_FIELDS`.
- `theseus-run npm run build:vercel-preview` — inspect the exact Build Output API artifact before deployment. The live function must report Node 22, `fra1`, 300 seconds and helpers disabled.

### Manual / E2E

- Read the existing project's Preview SSO/deployment-protection setting through the Vercel project's read-only `get_project` API surface (project `theseus-dreaming-worker-preview`, team slug `semyon-s-nakama`); require `ssoProtection.enabled === true` and `ssoProtection.deploymentType === 'preview'`. The current readback already confirms these values. Re-read at acceptance time. Do not treat anonymous 302 or a successful authenticated request as the sole setting readback.
- Inspect the new deployment by its unique URL; confirm exact source SHA, Preview target, Node 22 function runtime, `fra1`, and 300-second limit.
- Use only the already authenticated Preview surface. Run probe, then (only if storage is present) one discover, then exact-digest readback. Require zero inference-adapter invocations (externalModelCalls = 0) for probe/discover/readback. Probe may call OpenRouter key/catalog endpoints; discover makes public GitHub API requests. Never invoke run.
- If SSO, source identity, database binding, table availability, candidate digest, or readback equality is unknown, stop and record the precise blocker in issue #134.

The full canonical tools/dev/check passed against SPECD_DIFF_BASE=a2cbe0d0ad8f0f1220c43533c0fc3009f22a3745 on the current worktree. It passed repository contract, SpecD structural/diff checks, graph health, lint, JavaScript 677/677, Python 136/136, typecheck, build:check (including three bundled HTTP smoke passes), cloudflare:check dry-run, goal contract, reverse trace, shell syntax and whitespace. The run used a read-only NODE_PATH to the exact locked esbuild@0.28.2 already present under .mastra/output; no dependency install or symlink mutation was made. The earlier canonical attempt without NODE_PATH reached 673/674 because the root node_modules symlink could not resolve esbuild. This is local worktree evidence, not hosted CI for a new PR head. Hosted PR #222 previously passed 648/648 JavaScript tests and 54/54 review-gate tests but failed the stale graph snapshot (expected 10, actual 11); the local snapshot now expects 11. Exact committed-head CI and the 553-mutant receipt remain pending.

PR #222 is currently a draft at head `fdc65c0a34bbdb6ac600f66b874d25f67d522be0` (base `a2cbe0d0ad8f0f1220c43533c0fc3009f22a3745`). Its hosted `verify` failure was the stale 10-versus-11 graph snapshot; the local snapshot now expects 11. Its `vercel-pilot` mutation feedback shard was cancelled at 30 minutes before a receipt; the 60-minute timeout change and exact-head rerun remain pending.

## Open questions

_none_ — deployment and ledger availability are intentionally runtime gates. The counter semantics are defined above; no additional authority or data-egress decision is needed for this change.
