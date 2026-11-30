# Paired representation comprehension (#155)

Issue: https://github.com/TeaShaman-cyber/theseus-dreaming-worker/issues/155

Test whether the existing lossless columnar representation preserves a model's
ability to bind fields to the right card and source. This is a synthetic
representation stress test, not a new inference stage, RCA accuracy test,
statistical equivalence proof or justification to use an LLM for exact lookup.

Six packets / 24 manually specified answers cross-checked by a separate
deterministic selector oracle. Both arms use the existing serializer and
the same question and system text, no truncation, alternating arm order.
Treat malformed or incomplete JSON as a rejected response; compare exact
items and exact packets, including paired discordance. Null is not a
missing key. Provider-reported prompt/completion/total usage is separate
from byte and tokenizer counts. Finish other than stop is an output
rejection; missing accounting, model mismatch, nonzero reported cost or
transport failure stops the sequence.

The preregistered route is free-only Nous HY4 Flash, at most twelve
sequential attempts (six pairs), max 512 completion tokens, <=12 KiB request
bytes, 20 s deadline, temperature 0, reasoning disabled, no retries or
fallback. No real history or telemetry is transmitted. This is a bounded
synthetic experiment and catalog/usage evidence is not billing readback.

Verify frozen fixtures and scoring without network:
```
cd research/openrca && python3 -B -m unittest test_comprehension
# from repository root with the pinned compatible Node and installed dependencies
node --experimental-strip-types --test test/openrca-comprehension.test.mjs
```
The runner requires a clean Git checkout and a new JSONL basename in an
operator-selected external scratch directory. For each of the six fixture
IDs invoke `node --experimental-strip-types /absolute/checkout/research/openrca/run-comprehension.mjs --run ID ID.jsonl`
once; stop on first blocked attempt. `--verify ID file` reconstructs the
request hashes and scores from the receipt, without network.

## First execution: TRANSPORT_BLOCKED (2026-11-30)

Frozen source `c2ccc8f20d7349462f4feb46c670cd56e8727504`,
fixture SHA-256 `20a145756d22ba5e80bac909260295bfe6e44ff6bcdf2d26bb7b0fe2c4334313`.
The free catalog admitted the configured model and price fields. The first
verbose request received HTTP 404 in 184 ms. No content, observed model
identity or usage returned to the runner; the response body was not retained
on HTTP failure, so the exact provider error cause and billing are unknown.
No second attempt, retry or fallback was made. 1/12 attempts dispatched,
0/6 completed pairs, accuracy and token comparison **not measured**.
The rejected placeholder score is not a model-quality observation.
Receipt: `comprehension-observations/flat-binding.jsonl`, SHA-256
`51fcfabedc93ac365e0eca890cb3cdb416508cd2d29734dc02ccbb7433da8d5a`.
Offline replay verified request hash, fixture identity, receipt order and
terminal blocked summary. Do not mix this failed route with a later run.

## Separate StepFun execution: TRANSPORT_BLOCKED (2026-11-30)

Preregistered alternate model `stepfun/step-3.7-flash:free`, source
`fac47d8cdbea6e1b61a6274e45fba1cbfb1d6a7b`, same fixture digest,
same prompt and first packet. The catalog again admitted explicit zero
price fields. The first verbose request received HTTP 400 in 633 ms.
No bounded provider error code, content, observed model or usage was
available; cause and billing remain unknown. Stopped without retries
or fallback. 1/12 dispatched, 0/6 pairs; no model quality or token
comparison. This is separate from HY4 and is not pooled with it.
Receipt SHA-256 `882ffe286d8608cd112f7021890bf7625b36982e89b05210059814fe03d17213`,
offline replay PASS. No further model calls in this routing cycle.

## Separate hosted CPU arm: Model Usage Lab transfer (#155)

Reuses the already observed Qwen 2.5 0.5B Instruct CPU recipe from
[Model Usage Lab #25](https://github.com/TeaShaman-cyber/theseus-model-usage-lab/issues/25)
and its pinned public receipt (main bff9a87e9164bf957d38e6ae7dc2fcc056f4f464).
Model revision and seven file SHA-256 values are pinned independently of the
new run. This is a new model-specific calibration, not a continuation of
either failed Nous arm, a reviewer swarm, or a proposed production model.

Same frozen six fixtures / 24 questions, shared system text, same paired
message content and alternating arm order. No gold in model messages. Native
Qwen chat template, greedy FP32 generation, seed 7, four CPU threads, no
grammar or post-hoc repair, 4096 prompt tokens and 256 generated tokens max
per request. EOS and output-budget exhaustion remain distinct. Any rejected
output receives no credit; it is not evidence that the underlying semantic
task is impossible. Report per-arm exact items/packets, completion, paired
discordance and actual prompt/generated token counts. A zero-quality tie
does not establish equivalence. CPU timing includes a different runtime
and model, so cannot be pooled with provider attempts.

Hosted public GitHub Actions only; 8 GiB available memory and disk preflight,
20-minute job, no persistent weights, no inference API, no paid runner or
automatic fallback. The workflow retains only small receipts, not model
files. The source checkout, fixture and tokenizer/weight digests are recorded.
The existing JS scorer is a separate offline cross-check.

## CPU outcome: COMPLETE, no admitted model answers

Run 46498252311 / source 218dc2d completed all twelve generations with
EOS, no length stops. Verbose: 2819 input / 344 generated tokens;
compact: 2428 input / 253 generated tokens. Both arms 0/6 valid packets
and 0/24 strict item credit. Input savings 13.87%; not quality equivalence
or production efficiency. Raw outputs exhibit both format and semantic
errors. Full original receipt, runtime/resource evidence, independent
SHA-256 and analysis: research/runs/20261130-openrca-comprehension-cpu.
Both Python replay and independent JS request/scoring parity passed.

Post-run QA: CPU generation is now explicit opt-in via the commit message marker
[run-comprehension-cpu] on the research branch path trigger; verification-only
changes do not regenerate evidence. Dependency installation allows binary
wheels only. Offline verification reads bounded stdin bytes, not a CLI path.
These changes do not revise the historical execution source or its receipt.

## Single-question restricted readout (separate CPU diagnostic)

Protocol recorded in #155 comment 7290130806 before execution. The original
generation run is unchanged. For all 24 frozen questions, offer three distinct
manually chosen answer values, rotate them through X/Y/Z, and evaluate both
representations with identical options and alternating format order. The
existing deterministic oracle validates the correct choice independently.
144 CPU forward passes; no generated text and no model call for verification.
Preflight native chat framing and single-token continuation identity before
the first forward pass; retain all three raw logits. Select only the largest
candidate logit; a tied maximum abstains. Measure accuracy, paired discordance,
all-three-rotations correct and consistent answer identity, and prompt tokens.
Fixed-position and uniform random baselines are 24/72 per format (random is
an expectation). The 144 presentations are correlated, not IID samples.
Restricted choice provides answer candidates and changes both scope and
response mechanism relative to the original generation experiment; it does
not isolate their effects or establish free-answer competence. Exact lookup
remains deterministic in production. Model/cache/runtime pins reused from
the previous CPU arm. The [run-comprehension-choice] commit marker explicitly
selects this separate run; no API, paid runner, or persistent weights.

## Restricted choice outcome: COMPLETE, no reliable discrimination

Exact source 082ef93 / run 46500817442: all 144 forward passes complete.
Verbose 26/72, compact 22/72, fixed-position 24/72 and random expected
24/72. No question has a consistent selected answer across all three
rotations in either format, even counting consistently wrong choices.
Prompt 28583 versus 23903 tokens (-16.37%). This is not an equivalence
claim, but no demonstrated model usefulness for this deterministic lookup
task. The original generation failures cannot be explained solely by JSON
syntax compliance. Full original artifact and limitations:
research/runs/20261130-openrca-comprehension-choice.
