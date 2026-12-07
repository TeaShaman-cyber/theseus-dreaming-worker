# Proposal: preview-runtime-live-acceptance

## Motivation

Deploy the tracked public research pilot to the existing protected Vercel Preview and verify discovery plus exact candidate readback without inference. Before live acceptance, close a runtime observability gap: after an inference adapter has been invoked, a later storage/readback failure must not make already observed provider evidence disappear from the HTTP response.

## Current behaviour

The public run route creates a request-local `RunState`. Its single `physicalCalls` counter increments immediately before the runtime invokes the selected `infer` callback. The response exposes that same count under both `physicalCalls` and the compatibility field `externalModelCalls`; these are aliases, not independent counters.

The Preview function also parses bounded JSON directly from the raw Node `IncomingMessage` async iterator. Vercel's optional Node helpers read and restore the body through event listeners; a local reproduction confirmed that the original async iterator then yields no bytes. This makes an invalid JSON body appear empty and can bypass strict body-field validation.

Provider evidence is captured separately by the adapter's `onEvidence` callback. The adapter emits success evidence after a provider response, or failure evidence before rethrowing a classified provider error. `executePerspective` turns provider exceptions into failure journal events.

There are two later storage/readback failure paths:

1. `runDurablePool` catches an internal journal/storage exception and returns decision `STORAGE_UNKNOWN`. `runPublicBaselineForDiscussion` then performs a final `readPublicHypotheses`. At PR HEAD, if that returns report status `STORAGE_UNKNOWN`, `respondToRun` returns HTTP 503 but omits `providerEvidence`, even if the adapter already emitted it. The uncommitted worktree adds that evidence to the response.
2. If the final `readPublicHypotheses` throws rather than returning `STORAGE_UNKNOWN`, the exception escapes `runStoredPublicBaseline`. At PR HEAD `fdc65c0`, `handleRun` has no local catch around `context.runStored(...)`. The current uncommitted worktree adds that catch and preserves the digest, invocation-attempt count and provider evidence.

At PR HEAD, neither new handler-level failure regression is present. The uncommitted worktree adds one HTTP test for a returned `STORAGE_UNKNOWN` result and another for an exception escaping `runStored`. The real public composition has in-memory journal fixtures for the two distinct post-inference storage/readback failures.

## Proposed solution

Keep the durable runner and journal semantics unchanged. Make two narrow response-boundary corrections: when `respondToRun` receives report status `STORAGE_UNKNOWN`, include request-local `providerEvidence` alongside the digest and both alias fields; when the final readback throws through `context.runStored`, catch that exception locally in `handleRun` and return the existing typed error envelope with the same digest, count aliases and any evidence already emitted. The first path remains HTTP 503 `PUBLIC_HISTORY_UNKNOWN`; neither path retries, changes journal semantics or treats provider evidence as proof of persistence.

Add four complementary failure-path tests:

- Public composition: START append succeeds, the VALIDATED outcome append fails, and final readback reports unknown. Prove exactly one inference and `STORAGE_UNKNOWN`.
- HTTP handler: the injected runner invokes the real route wrapper once, emits provider evidence, and returns a production-shaped `STORAGE_UNKNOWN`. Prove HTTP 503 preserves digest, both aliases and evidence.
- Public composition: START and VALIDATED appends succeed, then the actual final `readPublicHypotheses` journal read throws. Prove the exception escapes after exactly one inference.
- HTTP handler: the injected runner invokes the route once and then throws. Prove the new `handleRun` catch returns a typed error with digest, both aliases and captured evidence.

The two composition tests prove the real journal/readback paths; the two handler tests prove their separate HTTP mappings. None claims to execute the live PostgreSQL runner.

Clarify the spec: `physicalCalls` and `externalModelCalls` are two response fields mirroring one runtime-owned invocation-attempt counter. The counter increments immediately before the `infer` callback. It is not proof of provider receipt, billing or successful completion. Provider evidence and journal state are separate facts.

For the Vercel Node function, set Build Output API `shouldAddHelpers: false` so the raw async-iterator body parser receives the original request stream. Extend the standalone artifact test to send a real JSON POST through a Node HTTP server backed by the built handler and prove that an unexpected field is rejected rather than silently treated as an empty body.

Then build and deploy the exact committed artifact to the existing Vercel project `theseus-dreaming-worker-preview`, Preview target only. Independently read back deployment identity and SSO protection. Invoke the read-only probe first; only if the existing candidate table is present, perform one bounded public discovery and read back the returned exact digest. Do not invoke `run`, migrate, grant access, alter bindings, create aliases or bypass SSO.

## Specs affected

### New specs

_none_

### Modified specs

- `default:worker/public-preview-runtime`: define the two response fields as aliases of one invocation-attempt counter; require observed provider evidence to remain visible when journal state is unknown after inference or a later readback exception; extend verification for both failure paths and the protected live Preview sequence.
  - Depends on (added): none

## Impact

- `src/runtime/vercel-pilot.ts`: add `providerEvidence` to the returned-unknown 503 response and add a local `handleRun` catch for a thrown post-inference readback. Both changes are present only in the uncommitted worktree, not PR HEAD.
- `test/vercel-pilot.test.mjs`: 26 new HTTP regression cases across response/security headers, provider-key/catalog eligibility, expiry, request parsing and bounds, digest/exclusion validation, database lifecycle, discovery/readback outcomes, and the two post-inference error mappings.
- `test/history-public-admission.test.mjs`: two real public-composition fault-injection tests: outcome-append failure followed by unknown readback, and a thrown final readback after successful appends.
- `test_py/test_specd_graph_links.py`: graph snapshot count currently expects 10 while the repository index reports 11; this is a stale snapshot correction, not a new spec introduced by this change.
- `.github/workflows/mutation.yml`: raise only the `vercel-pilot` mutation feedback timeout from 30 to 60 minutes as a bounded experiment; retain the existing 60-minute ledger shards and 30-minute default for other shards.
- `test/qa-contract.test.mjs`: update the workflow contract test to assert the extended timeout for both ledger and Vercel pilot shards while preserving the 30-minute default.
- `api/pilot.ts`, `tools/build/build-vercel-preview.mjs`, and `vercel.json`: the protected function entry point, Build Output API configuration and Preview routing boundary.
- `test/vercel-preview-build.test.mjs`: verify the helper setting and a real JSON POST through the bundled handler.
- Existing Vercel project `theseus-dreaming-worker-preview`, protected Preview deployment only.
- Existing Neon `dw_ledger.public_candidates` custody table; no schema or permission change.

## Technical context

The production path is `handleRun → runStoredPublicBaseline → runPublicBaselineForDiscussion → runPublicBaseline/runDurablePool → executePerspective → route.infer`. After the inference callback returns, the runner appends the outcome event. `runDurablePool` catches a journal exception and returns `STORAGE_UNKNOWN`; the public composition then performs another readback. The handler's `respondToRun` storage-unknown branch is therefore the missing evidence-preservation point. At PR HEAD, an exception from final readback escapes the handler without this local typed response. The uncommitted worktree adds a `handleRun` catch that preserves the digest, count aliases and evidence.

The runtime counter is incremented synchronously immediately before the inference callback. The two public fields `physicalCalls` and `externalModelCalls` intentionally mirror that one counter for response compatibility; there is no second counter to reconcile. The counter records an adapter invocation attempt. The provider adapter's evidence records what was observed from the provider transport. The journal's status records whether durable state could be verified. None substitutes for another.

The managed exe.dev shell has two Node runtimes: raw `/bin/node` is v18.19.1 (ABI 109), while the shared SpecD native dependency tree is built for managed Node v22.23.5 (ABI 127). `theseus-run COMMAND` prepends the managed Node 22 toolchain to `PATH`. Python graph tests and the canonical repository check MUST be invoked through `theseus-run`; invoking them directly from the raw shell fails while loading `better-sqlite3`, before graph assertions run. The same four graph tests pass 4/4 under `theseus-run python3 -m unittest test_py.test_specd_graph_links`. Do not reinstall or rebuild the shared SpecD dependency tree under raw Node 18.

The current worktree also has a broken project dependency projection: its root `node_modules` symlink resolves through `dw-native-public-review` and `dw-strict-model-json-54` to a 188 KiB directory without the locked `esbuild@0.28.2` package. The canonical local check reached 673/674 JavaScript tests; the only failure was `test/vercel-preview-build.test.mjs` being unable to resolve esbuild. No install was attempted because following the cross-worktree symlink could mutate another worktree. This environment prerequisite is tracked separately in Cloud Shell issue #14; the local canonical check remains blocked by that projection, but the hosted clean install already resolved the locked tree, so repairing the local projection is not a prerequisite for this PR.

The standalone Build Output API contains `functions/api/pilot.func`, explicitly targets Node 22 and `fra1`, sets a 300-second function limit, and must set `shouldAddHelpers` to false. Vercel's `addHelpers` implementation reads the body and restores `.read`, `.on` and `.addListener` through a `PassThrough`; the original `Readable` async iterator remains exhausted. A local Node stream reproduction yielded the original bytes on the first read and an empty stream on the second. The Vercel project's account-level default currently reports Node 26.x, so the deployed function metadata must independently confirm the function-specific Node 22 configuration. The project is `theseus-dreaming-worker-preview`; `semyon-s-nakama` is the Vercel scope/team, not the project name.

The live sequence remains deliberately non-inferential: probe reports existing bindings and table availability; discovery stages only a validated public candidate; readback uses the exact returned digest and verified journal state. Probe may call OpenRouter key/catalog endpoints to report eligibility, and discover makes public GitHub API requests. The guarantee is zero inference-adapter invocations (`externalModelCalls = 0`), not zero external HTTP requests. Missing storage or table availability is a stop condition, not permission to migrate or grant.

PR #222's hosted `verify` failure is understood: the workflow completed 648 JavaScript tests successfully and 54 review-gate tests successfully, then the graph snapshot test expected 10 specs while the actual graph reported 11 (46 files, 521 symbols). The local worktree's snapshot correction expects 11 and the four graph tests pass under managed Node 22. The `vercel-pilot` mutation shard instrumented 553 mutants and passed its initial dry run (391 ms), but produced no mutation receipt before the 30-minute job timeout. This is incomplete evidence, not a mutation-score failure. A 60-minute timeout is a reversible experiment, not a measured completion estimate; if it still yields no receipt, split the same mutant set into disjoint shards.

## Open questions

No unresolved scope, authority or data-egress decision remains. Outstanding evidence gates are exact-head QA, a complete mutation receipt, protected Preview deployment, and live probe/discover/readback. The 60-minute mutation timeout is a trial, not evidence that the shard will finish within that window.
