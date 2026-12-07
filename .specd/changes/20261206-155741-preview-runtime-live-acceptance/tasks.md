# Tasks: preview-runtime-live-acceptance

> Checkboxes describe the current worktree. Checked implementation items are local and uncommitted until they appear in a new PR head and pass hosted QA.

## 0. Review-driven pre-deployment follow-up

- [x] 0.1 Preserve evidence when an exception escapes the public run boundary.
      `src/runtime/vercel-pilot.ts`: `handleRun()` — catch an exception escaping `context.runStored(...)` after a route invocation and return the typed error envelope with digest, the invocation count aliases and captured evidence.
      Approach: wrap only the awaited runStored boundary; use existing `errorCode()` / `errorStatus()`; retain request-local `state.physicalCalls` and `state.providerEvidence`; do not retry or fabricate journal state.
      (Req: Explicit bounded inference)

- [x] 0.2 Preserve provider evidence when the runner returns STORAGE_UNKNOWN.
      `src/runtime/vercel-pilot.ts`: `respondToRun()` — add `providerEvidence: state.providerEvidence` to the existing HTTP 503 / `PUBLIC_HISTORY_UNKNOWN` response.
      Approach: do not change the status or imply persistence; include only evidence already emitted for this request, the exact digest and the existing count fields.
      (Req: Explicit bounded inference)

- [x] 0.3 Test the HTTP route boundary and both post-inference error mappings.
      `test/vercel-pilot.test.mjs`: 26 new HTTP regression cases extend the suite from 18 to 44. They cover response/security headers, provider key/catalog eligibility, expiry, strict request parsing and size, exact body fields, digest/exclusion validation, DB lifecycle, discovery/readback outcomes, and the two error mappings.
      Approach: the returned-`STORAGE_UNKNOWN` case asserts HTTP 503, exact digest, both count aliases, provider evidence and one inference invocation. The thrown-boundary case asserts the new `handleRun` catch returns the typed error with the same runtime evidence. The other 24 cases protect existing route contracts; they do not imply 24 new product requirements.
      (Req: Preview-only access boundary; Read-only probe; Bounded public discovery; Exact staged readback; Explicit bounded inference)

- [x] 0.4 Test the real public composition's post-inference storage failure.
      `test/history-public-admission.test.mjs`: use the real `runPublicBaselineForDiscussion` and existing in-memory stores; allow the START append, invoke the route once, fail the outcome append, then have final readback return `STORAGE_UNKNOWN`.
      Approach: make `journal.append` explicitly branch on event kind: delegate `START` to the in-memory journal (must succeed), throw only for the subsequent `VALIDATED` outcome append, and make the final `journal.read` return `UNAVAILABLE`. Assert append order `START → VALIDATED`, one route invocation, `attemptedPasses === 1`, runner decision `STORAGE_UNKNOWN`, and report status `STORAGE_UNKNOWN`. This proves the inner runner converts the journal failure instead of throwing through `handleRun`.
      (Req: Explicit bounded inference)

- [x] 0.5 Test the real public composition's final readback exception.
      `test/history-public-admission.test.mjs`: use the real `runPublicBaselineForDiscussion`, allow the in-memory journal to accept START and VALIDATED, then throw from the third `journal.read`, which is the actual final `readPublicHypotheses` readback.
      Approach: assert the exception escapes, exactly one inference occurred, and the in-memory journal contains one validated result. This proves the separate throw path that the HTTP handler's outer catch must preserve.
      (Req: Explicit bounded inference)

- [x] 0.6 Validate and review the spec and verification deltas.
      `.specd/changes/20261206-155741-preview-runtime-live-acceptance/deltas/default/worker/public-preview-runtime/spec.md.delta.yaml` and `verify.md.delta.yaml`.
      Approach: define `physicalCalls` and `externalModelCalls` as two compatibility aliases of one request-local invocation-attempt counter; add separate scenarios for returned `STORAGE_UNKNOWN` and a thrown final readback; keep provider evidence, invocation accounting and journal status as three distinct facts.
      (Evidence: native SpecD structural validation passed for both deltas; SpecD human review/approval remains pending and was not performed.)
      (Req: Explicit bounded inference)

- [x] 0.7 Align the graph QA snapshot with the indexed repository.
      `test_py/test_specd_graph_links.py`: `test_native_graph_positive_snapshot` — expect 11 specs, matching the current graph index.
      Approach: CI log confirms the only hosted `verify` failure was expected 10 versus actual 11 (46 files, 521 symbols); all 4 graph tests pass locally under managed Node 22.
      (QA: SpecD graph snapshot)

- [x] 0.8 Use the managed Node 22 toolchain for Node-dependent QA.
      `/usr/local/bin/theseus-run` — execution wrapper, not a repository file change.
      Approach: invoke node/npm commands and Python graph tests as `theseus-run COMMAND`; raw `/bin/node` is v18.19.1 / ABI 109 while the SpecD native cache is ABI 127 for Node 22. Do not reinstall or rebuild the shared cache under raw Node 18.
      (QA: SpecD native runtime compatibility)

- [x] 0.9 Transfer the local dependency-projection repair to Cloud Shell #14 (external to this change).
      The cross-worktree `node_modules` symlink issue belongs to `TeaShaman-cyber/theseus-cloud-shell#14`; no dependency install or cache mutation is part of Dreaming Worker #134. Hosted clean-install QA successfully resolved the locked dependencies, so this is not a gate for the current PR.
      (Disposition: transferred to owning issue; no local environment mutation)

- [x] 0.10 Extend the Vercel pilot mutation timeout as a bounded experiment.
      `.github/workflows/mutation.yml` and `test/qa-contract.test.mjs`: give `vercel-pilot` 60 minutes, preserve the existing 60-minute `ledger-*` rule, and leave all other shards at 30 minutes.
      Approach: update the exact workflow-expression contract test first; it failed against the old expression and passed after the configuration change. `theseus-run node --test test/qa-contract.test.mjs` passed 15/15. The 553-mutant execution and receipt remain in task 0.11.
      (QA: complete mutation evidence; timeout/cancellation is not a pass)

- [ ] 0.11 Run exact-head canonical QA and the full mutation shard.
      Additional implementation evidence: test/vercel-pilot.test.mjs strengthens existing boundary assertions against the 56 survivors. tools/build/build-vercel-preview.mjs disables body-consuming Vercel helpers; test/vercel-preview-build.test.mjs checks the generated setting and real HTTP POST. The focused combined suite passes 66/66. Mutation survival after these changes remains unverified.
      `tools/dev/check`, `tools/dev/specd-check`, `test_py/test_specd_graph_links.py`, and the `vercel-pilot` mutation shard.
      Approach: set `SPECD_DIFF_BASE` from PR #222's current `baseRefOid` and run the canonical `theseus-run ./tools/dev/check`; retain the exact-head hosted QA receipt as a separate gate. The previous canonical worktree check passed JavaScript 677/677, Python 136/136, graph 4/4, lint, typecheck, build:check, cloudflare:check, goal contract, reverse trace and shell checks using a read-only NODE_PATH to the locked esbuild package. The first completed hosted `vercel-pilot` shard ran 24m18s and produced a receipt: 557 mutants, 331 killed, 56 survived, 170 compile errors, 0 timeout, score 85.53, disposition `SURVIVORS_REQUIRE_CLASSIFICATION`. The 60-minute timeout is sufficient; this is a real mutation-threshold failure, not a timeout. Classify survivors and add missing behavioral assertions without lowering the threshold. A timeout/cancellation is not a pass.
      (Req: Preview-only access boundary, Read-only probe, Bounded public discovery, Exact staged readback, Explicit bounded inference, Separation of authority)

- [x] 0.12 Conduct the independent Haiku 5.5 review.
      OpenRouter default integration: `anthropic/claude-haiku-5.5`. The review covered the proposal, spec/verify deltas, design, tasks, source/test diff, CI evidence and Wolfram DAG results. It identified the PR-HEAD versus worktree catch contradiction and the need to distinguish inference invocations from provider API checks.
      (Evidence: independent review completed; model identity corrected from the stale 4.5 label)
      Evidence limitation: the raw Haiku response was not retained in the current worktree/history retrieval. The recoverable summary contains two actionable findings (PR-HEAD versus worktree state; invocation-attempt counter versus provider-confirmed request). No severity labels or declined-to-judge list are available, so none are inferred.

- [x] 0.13 Reconcile the two recoverable Haiku findings and prepare the human-readable SpecD package for review.
      Approach: verified the PR-HEAD/worktree distinction against source and the invocation-attempt/provider-evidence distinction against source and tests. Cross-checked every changed requirement and verification scenario against design, automated tests, manual acceptance steps and tasks. Restored both Mermaid and ASCII dependency maps. The raw Haiku response and severity/declined-to-judge labels were unavailable, so no additional findings or severities were invented. Downstream SpecD artifacts remain pending human review; no approval or lifecycle transition was performed.
      (Req: Explicit bounded inference; Preview-only access boundary)

## 1. Protected Preview deployment

- [ ] 1.1 Inspect the existing Vercel project and Preview bindings.
      Vercel project `theseus-dreaming-worker-preview`: confirm project identity, Preview target, SSO protection and required binding names without reading or disclosing secret values.
      Approach: use `theseus-run vercel project inspect` for CLI project identity and the Vercel read-only `get_project` API surface (project `theseus-dreaming-worker-preview`, team slug `semyon-s-nakama`) for SSO; require `ssoProtection.enabled === true` and `ssoProtection.deploymentType === 'preview'`. The current readback already confirms both values. Use non-JSON `theseus-run vercel env ls --environment preview` only if binding names need checking. Stop if project identity or protection is ambiguous.
      (Req: Preview-only access boundary)

- [ ] 1.2 Build and deploy the exact committed standalone artifact to Preview.
      `.vercel/output`, existing Vercel project `theseus-dreaming-worker-preview`: build from exact HEAD, deploy prebuilt to Preview only, skip domain assignment.
      Approach: run `theseus-run npm run build:vercel-preview`; inspect the function-only Build Output API and Node 22 / fra1 / 300-second config with `shouldAddHelpers: false`; deploy with `theseus-run vercel deploy --prebuilt --environment preview --project theseus-dreaming-worker-preview --skip-domain --yes`. Do not use `--verify`, `--prod`, or `--create-if-missing`.
      (Req: Preview-only access boundary)

- [ ] 1.3 Read back deployment identity and protection.
      Existing Vercel deployment record: verify deployment ID, source SHA, target, region, Node runtime, duration and SSO state.
      Approach: use `theseus-run vercel inspect <deployment-url> --json` for deployment metadata and re-read `ssoProtection.enabled` plus `ssoProtection.deploymentType` through the Vercel `get_project` read API; do not infer SSO from a successful function request or anonymous 302 alone.
      (Req: Preview-only access boundary)

## 2. Live zero-inference acceptance

- [ ] 2.1 Invoke probe and establish existing ledger availability.
      Protected Preview `/api/pilot?action=probe`: record runtime, source SHA, region, schema, candidate table, expiry and pinned-model eligibility.
      Approach: use the already authenticated Preview surface; require zero inference-adapter invocations. OpenRouter key/catalog HTTP checks are expected for eligibility reporting. If the table is absent or storage is unknown, stop without migration, grant, binding change or discovery.
      (Req: Read-only probe; Bounded public discovery)

- [ ] 2.2 Discover and stage one bounded public candidate if available.
      Protected Preview `/api/pilot?action=discover`: record result, exact digest if returned, request count and source references.
      Approach: invoke once using the fixed allowlist and historical exclusions; require zero inference-adapter invocations (`externalModelCalls = 0`); public GitHub API requests are expected. Do not fabricate a candidate if discovery returns none and never invoke `run`.
      (Req: Bounded public discovery; Separation of authority)

- [ ] 2.3 Read back the exact staged digest.
      Protected Preview `/api/pilot?action=readback`: compare exact candidate bytes, references and verified journal state.
      Approach: pass only the digest returned by discover; require exact equality and zero inference-adapter invocations. Readback uses storage/journal APIs only and must not perform provider eligibility lookup. If no digest was returned, stop and record the no-candidate outcome.
      (Req: Exact staged readback)

- [ ] 2.4 Record the independent receipt in issue #134.
      GitHub issue #134: deployment ID, source SHA, SSO, probe, table, discovery result/digest, source references, readback and call counts.
      Approach: exclude secret values and private history; state clearly that no inference or canonical promotion occurred.
      (Req: Separation of authority)
