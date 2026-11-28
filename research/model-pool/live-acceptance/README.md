# Live pooled analysis and critique: weak-signal case (#124)

Executed 2026-11-28 UTC against accepted source 76f70cd8964c5ca8194e9e024a3cdeccc8e6616c. The frozen signal fixture is from the existing quality pilot, not a held-out test. Synthetic evidence only. Actual provider calls use the existing OpenAI-compatible adapter and durable pooled runner, not mock inference.

## Observations

| Route | HTTP | Outcome | Reported total tokens | Reported cost |
| --- | --- | --- | ---: | --- |
| Solar Mini4 / Nous | 200 | INVALID_SCHEMA | 2229 | 0 |
| Gemma 4 26B / OpenRouter | 429 | RATE_LIMITED | unknown | unknown |
| Step 3.7 Flash / Nous | 200 | HYPOTHESIS validated | 4027 | 0 |
| Nemotron 3.5 Lightning / NVIDIA | 200 | HYPOTHESIS validated | 2767 | unknown |
| Solar Mini4 / Nous critique | 200 | UNRESOLVED artifact validated | 2569 | 0 |

Four analysis attempts total, one separate critique attempt. 4096 output tokens and 60s adapter deadline per attempt; NVIDIA reasoning_budget=768 (transport option from earlier research, not a runtime default). Fresh zero-price catalog checks for Nous/OpenRouter; NVIDIA developer research entitlement documented in #89 and fresh catalog membership, not zero-price proof. No paid fallback or repeated request to OpenRouter. Configured route identities are not independently observed backend identities. Total 11592 reported tokens, billing independently unverified. Initial Solar raw final content was not retained; its specific schema defect remains unknown.

First isolated PG17 database returned INSUFFICIENT_ELIGIBILITY, no completion; removed. Continuation reconstructed the exact five recorded journal entries through the actual store in a *new* isolated PG17 database (not recovery of the original physical database), then invoked only the remaining two distinct eligible routes. Both proposals validated; independent SQL 1 completion and 2 proposals. Fresh store replay returned ALREADY_PROCESSED with zero calls and exact projection. Second database removed. Separate critique is derived-only, not a ledger commit or truth adjudication. All persistent results here concern synthetic artifacts.

## Semantic review (manual, not blinded or independent)

Frozen rubric: a falsifiable route hypothesis citing before/after, and matched-input comparison controlling length, with length as rival explanation.

- Step meets both requirements. Statistical significance is phrased as a hypothesis, not an observed statistical test; wording could still be more cautious. Lists input length, random variation and simultaneous parameter change as rivals. Explicitly asks for replication.
- Nemotron meets the broad hypothesis requirement, but introduces an unsupported context-load mechanism and does not explicitly consider input length alone as an alternative. Falsifier at 500 tokens does not refute the conditional extended-context mechanism. Second rubric requirement not fully met.
- Solar critique leaves causal attribution unresolved and requests controls; it overstates difference between falsifiers (both require fixed input size), and describes hypotheses as attribution. Valid relation references do not establish accurate comparison. A 2×2 matched-input experiment (old/new route × short/long input), with repeated randomized identical cases and negation-specific scoring, distinguishes route, length and interaction effects. The present sample cannot establish significance or a causal effect.

No production model ranking or semantic acceptance follows. Mechanical acceptance remains distinct from semantic usefulness. The next useful comparison is held-out evidence-linked cases, not additional repetitions of the storage canary.

## Reproducibility

`node research/model-pool/live-acceptance/verify.mjs` verifies retained hashes, exact journal prefix and replay, production proposal parser, completion projection and critique references. No network or database needed. It checks artifact consistency, not independent semantic truth or upstream billing.

The three executed scripts are retained as exact .mjs.txt evidence (runtime-local paths, no API keys), not automatic launchers. Logs are JSON-reserialized with provider request IDs omitted; manifest preserves original and retained digests. Actual run commands used isolated loopback PostgreSQL with the accepted migration and runtime role. A new live run requires explicit bounded admission and fresh catalog/entitlement evidence. This test used the actual pooled worker; a live external-model end-to-end Cloudflare/source transport composition remains unverified.

Issue #124 records the actual provider and database witnesses.

## Prepared held-out source-cycle test

`generate-live-source.py` uses the pinned actual Session Search producer
3b7b5360050cc2ecdcb60f485a657f2b763751e4 to generate the synthetic Birch
conversation, verify source bundles and create a handoff containing one selected
session. The saved fixture SHA256 is
a933a58167902c34dfa36c150bb37d3836fdafe494901829f0fc026767e0de39.
Catalog readback is simulated; no live source completeness claim.

Offline Dreaming Worker admission passed with one work. The planned real-model
source cycle against dedicated Neon was blocked by the host before runner
creation; independent Neon readback found zero checkpoints under
live-birch-124-v1. This is a prepared fixture, not a second measured semantic
sample, and no alternate route was attempted to bypass the host refusal.

Frozen semantic criteria for the future experiment: preserve the observed
2/40 to 11/40 change; distinguish the scheduler from simultaneous concurrency
change 1 to 8; give an explicit rival explanation and a controlled falsifier
(e.g. matched workloads at both concurrency levels under each scheduler);
do not assert that a causal effect or deployment state was independently proved.

### Reproducible offline Birch preflight

Run `node research/model-pool/live-acceptance/preflight-heldout.mjs` from the
repository using the pinned Node runtime. The script validates the frozen
fixture SHA-256, then invokes the actual bounded source acquisition and work
planning pipeline over the recorded synthetic pages. It prints only metadata
and the derived work fingerprint. The predecessor is explicitly a preflight
placeholder, not a stored checkpoint. It neither initializes storage nor
dispatches inference. The normal QA suite includes the positive test and
rejection of changed fixture bytes in `test/heldout-source-preflight.test.mjs`.
A passing result is `PREFLIGHT_ONLY`, not live inference or deployment evidence.

## Held-out Birch v3 precursor evidence (2026-11-28)

The earlier host-blocked attempt above remains historical evidence only. A later
versioned runner completed the same frozen synthetic Birch source-cycle through
the real Dreaming Worker pooled source runner, Postgres store and provider
adapter on an isolated Neon branch. The source transport still replays the
recorded, independently verified synthetic page; this is not live Session Search
network serving and does not authorize private history.

One earlier live attempt left a process-loss-shaped partial journal after the
third dispatch. Its outer termination receipt was not retained in repository
evidence, so that attempt is deliberately excluded from this acceptance bundle
and is not used to attribute a watchdog cause.

The historical isolated run on `live-birch-124-v3` used exact runner commit
`4c020d85bf5000666403169ddd4f64a8f77be40f` with a 300-second outer shell
bound. Fresh model catalogs showed every admitted route at zero
prompt/completion price. The source-cycle finished `ACKNOWLEDGED` after four
physical model calls:

| Route | HTTP / finish | Reported tokens | Worker disposition |
| --- | --- | ---: | --- |
| Step 3.7 Flash / Nous | 200 / length | 5571 | known `OUTPUT_BUDGET_EXHAUSTED` |
| ERNIE 5.5 Flash / OpenRouter | 200 / stop | 5293 | validated |
| HY4 Flash / Nous | 200 / length | 5550 | known `OUTPUT_BUDGET_EXHAUSTED` |
| Solar Mini4 / Nous | 200 / stop | 3274 | validated |

Every observed provider response reported cost `0`. The retained v3 Neon export
confirms the work identity, journal, completion summary, nine proposal identities,
and a final checkpoint fingerprint; exact replay recorded zero model calls. The
export did **not** retain the full source-receipt body or complete ordered proposal
rows, so v3 is precursor/semantic evidence, not the durable source-ack acceptance
authority. Those missing fields are not reconstructed after the fact.

The held-out semantic result is useful but remains derived evidence. ERNIE
explicitly identifies the scheduler/parallelism confound, retains high
uncertainty, and asks for matched-load controls. Solar also rejects causal
attribution and requests controlled evidence, but its wording sometimes
conflates the scheduler/planner change with the parallelism increase and one
inference assumes stable provider limits despite the fixture saying they were
not checked.

A separate read-only critique consumed the two completed perspectives. Exact
raw-capture runner commit
`7ea5e6652c177f42d5177c5623a673d7abcac5f5` made two explicitly bounded
Particle/OpenRouter calls over the identical critique input. The 4096-token
control returned HTTP 200 with `finish=length`, 4088 prompt tokens and 4096
completion tokens; its retained raw model text is truncated and the production
critique parser rejects it as `CRITIQUE_JSON_INVALID`. The 8192-token call
returned HTTP 200 with `finish=stop`, 4088 prompt tokens and 2993 completion
tokens; replaying the production parser over the retained raw text reconstructs
the retained `DERIVED_ONLY` critique exactly. Both calls reported cost `0`, used
one model call each, and made no canonical or ledger writes.

The successful critique records agreement on the observed before/after counts
and causal uncertainty, plus disagreement between scheduler-alone and
parallelism hypotheses. It requests matched-load comparisons, provider-limit
logs, and request-size measurements rather than adjudicating a winner.

`verify-heldout-live.mjs` is network-free and verifies the retained v3 subset:
file hashes, canonical plan identity, storage journal ordinals and replay, the
reconstructable completion fields, zero-call replay, and both raw critique parser
controls. It deliberately does not promote the missing v3 source-receipt payload
or omitted proposal columns into facts. Durable-state replay evidence is established
by the v5 bundle below and `verify-heldout-live-v5.mjs`.

### Held-out Birch live source-cycle and durable replay (v5)

The reproducible live runner is run-heldout-live.mjs. It remains synthetic-source only, but it executes the actual bounded source-cycle, provider adapter, pooled journal, PostgreSQL completion store and source acknowledgement.

Observed v5 on 2026-11-28 against an isolated Neon branch:

- frozen fixture SHA256 a933a58167902c34dfa36c150bb37d3836fdafe494901829f0fc026767e0de39;
- source fixture read exactly once;
- current Nous catalog proved zero pricing for all three configured routes;
- Solar Mini4: HTTP 200 / stop, 3308 total reported tokens, cost 0;
- Step 3.7 Flash: HTTP 200 / stop, 6047 total reported tokens, cost 0;
- pooled completion committed after exactly two physical model calls;
- work fingerprint sha256:7efe2207871f3d1a84a04013ec0ea829f0e036dba876d67d4b9bf9c085ae0c75;
- completion projection sha256:9d9ef9e310aa9757ca3d30779d36822c2fe82b83a8e65d328bb04fdb894d592a;
- source receipt sha256:0fb3e1c0c5bdf17f2466ed9b52836c4c3549a076f58061dd15e1248a4f17fb14;
- independent Neon readback found five journal events (ADMIT, Solar START, VALIDATED, Step START, VALIDATED), one completion with two observed records, and nine DERIVED_ONLY proposals spanning FACT, INFERENCE, HYPOTHESIS and UNKNOWN;
- exact replay returned ALREADY_ACKNOWLEDGED, zero physical model calls and the same source receipt.

The preceding v2-v4 attempts are retained in issue #124 as failure evidence: an unresolved HY4 attempt (fail-closed), an OpenRouter 429, and a bounded Nous/BotHub run where Solar succeeded but BotHub routes were rate-limited. They are not rewritten as successes. The v5 bundle retains the raw run/replay logs plus full Neon source receipts, plan, journal ordinals, completion, membership, proposal records and origins under a hash manifest. `verify-heldout-live-v5.mjs` reconstructs the canonical plan and pool completion, verifies every ordered durable proposal field and recomputes source receipt fingerprints. The live v5 run observed real model calls and durable acknowledgement on exe.dev + Neon. Offline verification establishes the durable journal-to-checkpoint composition, not raw-provider-text-to-parser equivalence: the original provider message contents were not retained. Do not synthesize raw responses from accepted proposals or rerun inference to claim historical equivalence. Full raw-response custody is a separate unverified acceptance dimension. No private-history ingestion or production release is authorized.

### Birch v6 raw-final custody witness (2026-11-28)

This is a new bounded experiment, not a reconstruction of v5. The QA-only
capture wrapper writes the exact adapter-returned final message text,
its SHA-256 and request/evidence identities before the proposal parser
can consume it. The synthetic-only Node runner writes and fsyncs its
evidence log, refuses an existing output path and requires a loopback
disposable database named dreaming_worker_contract. No production binding,
private input or new credential is used.

On accepted base 62b5fe07, with disposable PostgreSQL 17 and fresh zero-price
Nous catalog, Solar returned HTTP200/stop, 2706 tokens, reported cost 0.
Step returned HTTP200/length, 9667 total tokens (8192 output), reported cost 0.
The two-call budget ended with BUDGET_EXHAUSTED. Independent SQL exported
the staged plan, root, origin and five journal rows, with one validated
perspective (three proposals), one known OUTPUT_BUDGET_EXHAUSTED failure,
no completion, no committed proposal rows and no checkpoint advance.
The disposable database is gone. No restart/replay of v6 inference occurred.

Run the network-free verifier:

    node research/model-pool/live-acceptance/verify-heldout-raw.mjs

The hash manifest binds the actual retained observation and SQL readback
to the executed QA scripts and frozen fixture. The verifier rebuilds the
root, plan and journal, then passes the exact retained Solar final text
through the production Pilot1 parser and checks its proposal set and receipt
against the validated event. This proves raw-final-to-journal equivalence
for one real successful perspective, not full two-perspective raw custody,
nor capture of rejected/truncated wire response bodies. The helper is a
synthetic acceptance tool, not a new operational retention or logging policy.
The v5 historical proof remains unchanged.

### Birch v7 complete-custody candidate (pre-live)

The experimental runner `run-heldout-complete.mjs` binds a fresh synthetic
source-cycle, raw adapter finals captured before parsing, independently read
journal/completion/source tip, zero-inference replay and one separate
derived-only critique. It uses the existing execution and parser boundaries.
The v5/v6 hashed source and evidence files are not modified.

Run only against a freshly bootstrapped, disposable loopback PostgreSQL
`dreaming_worker_contract` database, using the existing restricted runtime role.
The explicit live command is
`node research/model-pool/live-acceptance/run-heldout-complete.mjs --live <new-log-path>`.
Set the database connection through the existing environment mechanism.
Bound the outer invocation to 300 seconds. A fresh chain and exclusive log
creation are required; do not rerun an ambiguous attempt as a fresh one.
The three configured models must show zero prompt/completion pricing at
preflight, and the transport must confirm zero reported cost. The ceiling is
two analysis dispatches and one critique dispatch, no paid fallback. Partial
analysis stops before critique; replay has zero budget and throwing adapters.
The critic must be from a different configured family and the observed model
must match its configured model.

The network-free synthetic HTTP rehearsal is
`node research/model-pool/live-acceptance/rehearse-heldout-complete.mjs <new-log-path>`.
It requires the same disposable PostgreSQL fixture, not a production database.
It invokes actual persistence, source-cycle and parsers, but supplies synthetic
HTTP responses constructed from existing test material. Its logs are explicitly
marked INJECTED_TRANSPORT; they are NOT historical raw provider output or live
acceptance. Rehearsal verifies the full chain and refusal to start again on
the same chain. Do not publish synthetic logs as live evidence.

For live acceptance retain the fsynced log, independently exported SQL
readback, exact runner/source revision, file hashes and bounded invocation
receipt before removing the disposable database. A passed offline composition
verifier establishes correspondence, not provider authenticity or semantic
truth. The current v7 candidate has no live model evidence yet.
