# Typed evidence preparation pilot (#97)

Approved scope: https://github.com/TeaShaman-cyber/theseus-dreaming-worker/issues/97#issuecomment-7259879493
Preregistration: https://github.com/TeaShaman-cyber/theseus-dreaming-worker/issues/97#issuecomment-7259897575

Independent implementation inspired by EviRCA and Progressive Crystallization; no unlicensed source copied. OpenRCA is an independent benchmark reference; neither its data nor scorer was used in this synthetic experiment.

Eight frozen synthetic snapshots, three obligations per case, manual gold state and evidence references. Same policy and fixture-owned metadata for both arms. Validate typed records against subject/revision, source role, freshness, schema version and status vocabulary. Missing eligible observations, pending or conflicting records produce U, not F. Eligible prose and any receipts about the same obligation remain unresolved and are sent together in one model call. No call when all obligations are resolved. Fixture metadata is not authentication; model interpretations remain advisory.

Executed SHA: 2aa3cc8063cd3c48c5bd1a2ed3f22fedb90e26f2. HY4 Flash free via Nous, temperature 0, reasoning disabled, cap 512, 20s deadline, no retries. All 12 calls HTTP200, reported cost zero.

| Arm | Correct decisions | Exact state/ref | Resolved | Calls | Tokens | Sum latency ms |
|---|---:|---:|---:|---:|---:|---:|
| Raw | 8/8 | 24/24 | 8/8 | 8 | 3596 | 22306 |
| Deterministic | 4/8 | 19/24 | 4/8 | 0 | 0 | 0 |
| Hybrid | 8/8 | 24/24 | 8/8 | 4 | 1299 | 9344 |

Zero unsupported ALLOW in all arms. Token reduction 63.9%, call reduction 50%. Deterministic-only abstains on four mixed cases. Small designed fixtures, not a held-out real corpus; 50% fully structured coverage by construction. No claim of general extraction reliability, production savings, source authentication or safe promotion. Provider metrics are recorded, not independently billed/verified.

From this directory with Node 24, run:
- node --test test-prepare.mjs test-receipt.mjs
- for f in observations/*.jsonl; do node pilot.mjs --verify "$(basename "$f" .jsonl)" "$f"; done
- (cd observations && sha256sum -c SHA256SUMS)

Receipt bytes and execution SHA pinned; replay checks requests, order and outcomes. No network needed for verification. Archive integrity is not evidence truth.

Next: held-out paraphrases and independently labeled public typed evidence; measure actual coverage and conditional semantic quality. Separate bounded OpenRCA telemetry experiment. No production/authority/storage/dependency changes.

Corrective SpecD review: the native lifecycle was added after the initial experiment in response to PR #137 review. It does not retroactively certify the initial run. Future --run requires a clean Git checkout (tracked and untracked status), exact HEAD before the first network call and recheck before receipt creation. Use output paths outside the checkout. This is a source-custody guard, not a concurrency lock or verification of installed dependencies. Historical receipts remain unchanged.

Quality follow-up: the execution-source guard uses /usr/bin/git on the governed
Linux runner instead of searching PATH. Other platforms without this executable
are unsupported by this research harness. Explicit code-unit ordering preserves
the existing fixture digest and archived receipt/wire identity; it is not a
locale-dependent alphabetical sort. No historical receipt changed.

Admission follow-up: both arms now require exactly the eligible reference set
for each requested atom. When typed evidence alone decides a premise, the
raw model response must also match its deterministic state to be admitted;
semantic interpretation remains advisory. All eight pinned historical receipts
replay unchanged under this stricter check. Future free-only calls require
explicit zero prompt and completion prices and zero values for every additional
catalog price field; absent, malformed or nonzero prices block dispatch. This
is catalog evidence, not an independent billing guarantee. The receipt test
passes --experimental-strip-types for the declared Node 22 minimum.

Future calls with absent or malformed total token usage retain null and stop
the comparison rather than recording a fabricated zero. A zero-call arm
still records zero. The existing eight measured receipts are unchanged.
SpecD schema-std 0.1.1 deliberately normalizes checked task boxes before
hashing (tasks.preHashCleanup normalize-checkboxes); raw tasks.md SHA256 is
not the validatedHash. Native CLI 0.2.0 status on an isolated copy of the
corrective archive confirmed all five artifacts complete, no blockers.

Current live receipt invocation: choose an empty scratch directory outside the clean checkout, then run `node /absolute/checkout/research/evidence-preparation/pilot.mjs --run all-verified receipt.jsonl` there. The output must be a new JSONL basename in the chosen directory. The descriptor stays open across the attempt and summary; elapsed milliseconds are rounded from a monotonic clock. Historical receipt bytes are unchanged.

## Held-out synthetic semantic follow-up (#97)

Protocol: #97 comment 7290519831, separate from the #155 small-model format
experiments. New authored cases in heldout-fixtures.mjs: quotation versus
independent observation, paraphrase, minimal semantic change, simultaneous
conflicting replay, hypothetical and negation with revision/role/freshness
decoys, and a structured-only control. Gold labels and reference sets are
frozen before execution, checked against deterministic eligibility, and
never supplied to the model. This is held-out relative to the old fixtures,
not a real or independently human-labeled dataset.

Raw and hybrid arms use the same new prompt, model and cases; only hybrid
runs deterministic preparation before inference. No call when fully typed
evidence suffices. Distinguish unresolved from U; a known F can settle the
conjunctive decision even if another premise is unassessed. A model's
valid state/ref artifact remains advisory. Measure exact state/ref,
complete binding and decision separately. Stop at first transport,
identity or accounting failure; rejected semantic artifacts remain visible.
Eleven planned calls maximum (6 raw, 5 hybrid), sequential, one explicit
free Solar Mini4 route, 20 s deadline, <=12 KiB request, <=512 output
tokens, no retries, paid fallback, private data, or model authority.
Catalog and usage reporting do not prove independent billing.

Run only from a new scratch directory outside a clean frozen checkout:
node /absolute/checkout/research/evidence-preparation/run-heldout.mjs --run ID ID.jsonl
Run each ID once, in fixture order, stop on first blocked case. Offline
replay: node research/evidence-preparation/run-heldout.mjs --verify ID < ID.jsonl

### Solar route: blocked; separate hosted CPU trial

Solar Mini4 catalog reported all prices zero; first raw request returned
HTTP 400 after 1169 ms, no observed model identity, content or usage.
Only one dispatch; zero complete pairs. Stop as preregistered. Receipt
heldout-observations/solar-quoted-report.jsonl, SHA-256
ec7ba737561f41d3d1ba182d3f4baa2dff59c312efc4b0359410a32b655b1177,
execution source fa221ae90c86e84dc642c4789c73387286fafda3. No quality
or actual billing conclusion.

Separate trial (#97 comment 7290690917) reuses the Model Usage Lab #28
exact Phi-4 Mini Q4_K_M weights and llama.cpp b12849 binary archive
pins. Original model MIT, nongated; public derivative card attributes
the original model but has no separate license tag. No redistribution.
Same six cases, messages and counterbalanced arm order, native local
chat template, JSON-object decoding, temperature 0, seed 7, no prompt
cache reuse, no context shifting. Preflight every template/tokenization
before inference, 4096 prompt/512 output tokens, 8192 context, max eleven
sequential attempts, 180s per call / 20min job, stop on transport,
identity or accounting error. Local measured tokens, no provider cost
field. Public hosted runner only, fixed loopback, eight GiB disk/RAM
gate, no persistent weights or paid API. The commit marker
[run-heldout-cpu] selects execution; subsequent QA does not rerun inference.
The two routes' observations remain separate. Verify CPU receipts via
node --experimental-strip-types research/evidence-preparation/run-heldout-cpu.mjs --verify ID < ID.jsonl.

### Phi-4 Mini CPU outcome

Run 46505067164 / source 8c33567 completed six cases and 11 model calls.
Raw 3/18 exact state/ref, 1/6 correct decisions; hybrid 13/18 and 2/6;
deterministic alone 12/18 and 1/6. Only one admitted model artifact in
each arm; hybrid resolves one of six residual premises. Raw 2617 input /
239 completion tokens versus hybrid 1538 / 1111, total 2856 versus 2649.
Two hybrid responses exhausted the 512-token cap with repeated state keys.
Summed latency 57.056 versus 164.944 s. Input savings alone do not prove
efficiency. No deployment recommendation. All 17 original payload files
and manifest independently hash-verified, exact summaries replayed;
separate Python calculation confirmed admission, state/ref and decisions.
Archive: research/runs/20261130-heldout-premise-phi4.

## Conditional semantic interpretation refresh (#97)

Model Usage Lab #30/#31 missing-edge and exact QA scope controls motivated
a separate scripted semantic refresh control. Exact atom-local input
identity versus full replay: 30 vs 42 interpretation requests, zero
premise/decision mismatches over 26 snapshots (four blocked); whole snapshot
38 requests; cited-source-only 18 requests but 13 stale hits, one rejected
incomplete candidate. Roster checks require exact per-atom links and scope,
not only matching source ID sets. Preserve all sources and alternatives.
This proves only conditional request identity and fixture parity; admission
cannot guarantee semantic correctness, and real model savings are unmeasured.
See research/runs/20261201-semantic-refresh for limitations and exact replay.
