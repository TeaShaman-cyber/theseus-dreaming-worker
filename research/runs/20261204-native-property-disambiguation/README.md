# Bounded candidate disambiguation (#190)

Prospective author-labeled calibration (not independent or blinded gold).
Fixture/design frozen at 2bfbd7abf7bf5a8520dd35eca512f1e8df22c91b before
implementation; exact wire frozen at f3ab2ceb32fa6f54797d9fa4bca0c63195963cad
before dispatch. Accepted lookup #208; strict/keyword selection PR209.

24 rows, 12 positive and 12 negative intents. Unchanged strict selection
resolves three; deterministic candidate retrieval leaves three empty,
including positive d12 (implicit sixth Birch run alias). Candidate coverage
11/12 positives. One batch of 18 remaining rows, 1–5 descriptors per row,
no answer values, raw archive or labels in the wire. Exact candidate IDs or
UNKNOWN only. Native NIM Super High developer-testing profile, one call,
no retries or paid fallback. HTTP200/stop/DONE, 35.5472 s, 4482 prompt,
3183 completion, 2303 reasoning, 7665 total reported tokens. Served ID
private/nvidia/nemotron-3.5-super-120b-a12b differs from requested ID, not
proof of weight identity. Actual debit UNKNOWN; no price saving claim.
Raw response and request remain in a private VM directory. The terminal
receipt and decisions are sanitized, replayed against original raw bytes;
request ID removed. Existing main-branch curl capture was used, not the
unmerged PR207 phase instrumentation.

| Method | Correct positive | Missed positive | Wrong selection | Correct abstention |
|---|---:|---:|---:|---:|
| Strict | 3 | 9 | 0 | 12 |
| Keyword | 8 | 4 | 5 | 7 |
| Hybrid | 10 | 2 | 1 | 11 |

Conditional model selection: 7/8 positive, 9/10 negative. The wrong
selection d20 asks for lifecycle scope; model chose an artifact-content
member hash. Deterministic lookup verified its custody but did not repair
incorrect intent. d11 abstained on the author's intended main script;
that label itself relies on filename interpretation and the refusal is
reasonable under a strict uniqueness requirement. d12 is a candidate
recall miss, never presented to the model. Separate these failure classes.
No tuning on the evaluated cohort, no general language coverage claim,
no automatic adoption. Next test explicit scope constraints independently
of LLM, and broaden candidate retrieval only on a fresh cohort; retain
UNKNOWN for unresolved implicit references.

Replay: Node 22 `prepare.mjs plan` and `prepare.mjs compare` reproduce
candidate-plan.json and comparison.json after two existing verifier lines.
Python research venv `dispatch.py plan` reproduces wire-plan.json; `verify`
requires original private capture (never repeats a request). 595/595 JS
and 284/284 research Python tests, including eight new focused tests,
passed before dispatch. SpecD structural validation 10/10. No production
or canonical-memory changes. The model's reasons are untrusted data.

Review maintenance: Sonar findings on batch validation complexity, repeated
request filename, and default key sorting were addressed without changing
the frozen payload or result. The original source and manifest remain at
13bd19a430b7a9a77354b2a168f35bd1a5b41409 (dispatch source frozen at
f3ab2ceb32fa6f54797d9fa4bca0c63195963cad). Current manifest covers maintained
replay code. Candidate plan, wire plan, comparison and private terminal
replay verified identical; no new model call. Full local QA: 600 JS,
284 research Python tests and SpecD 10/10 PASS.

CodeRabbit follow-up: the completed historical dispatcher is now read-only.
The old run entry point rejects before any preflight or dispatch; a new
experiment needs a separately admitted runner. Replay binds the private
request length and digest to the frozen plan and checks the admission
against its archived receipt. Missing historical capture evidence reports
ATTEMPT_OUTCOME_UNKNOWN, not proof of no delivery or billing. Historical
source at f3ab2ce and original archive remain unchanged in Git history.
Three regression tests reproduce the earlier deficiencies and pass after
maintenance; existing private terminal receipt is unchanged.

Review maintenance: missing capture directory now returns ATTEMPT_OUTCOME_UNKNOWN,
consistent with missing capture files. Original evidence and wire plan unchanged.
