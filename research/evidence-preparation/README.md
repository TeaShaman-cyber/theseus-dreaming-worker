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
