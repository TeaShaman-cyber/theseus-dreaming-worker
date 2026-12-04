# Design: matched packet QA

## Non-goals

No general retrieval or semantic truth benchmark, automatic routing,
paid fallback, production change or new authority.

## Approach

Twelve fixed questions: eight common answerable facts, two deliberately
omitted details, two unknowns in both arms. Expanded archive contains
full selected historical receipt/readback/observation files, not original
scientific datasets. Compact arm is the exact #204 packet. Identical
system instruction, question order, model and native generation ceiling.
Return exact values or UNKNOWN plus brief reasons. Score value correctness
against pre-frozen per-arm answers; inspect reasons separately. Unknown
on omitted detail is proper abstention, not equivalent to factual coverage.
Literal Particle free route, current quota/pricing guard, two serial
requests, no retry. Reuse earlier qualified streaming transport and private
capture custody. Freeze both requests and rubric before calls. Preserve
provider accounting, terminal status, raw digest and final response.
Independent discovery and semantic support remain separate.

## Affected areas

- research/runs/20261204-native-packet-matched-qa/
- research/evidence-workspace/test_native_packet_matched_qa.py

## Key decisions

Fixed scopes from prior experiments; no independent held-out claim.
Two batched calls measure aggregate reported tokens and request duration,
not per-question costs or causal performance. #204 dependency pending;
no promotion before parent accepted.

## Trade-offs

One realization per arm, sequential hosted load, answerable details
different by design. Only simple scoped facts, not general dreaming.

## Spec impact

No-op deltas.

## Testing

Exact paired request invariant; no answer key in payload; roster and
strict answer schema; explicit unknown; malformed/incomplete response
not accepted. Existing research QA and frozen raw capture readback.

## Transport diagnostic correction before further dispatch

Preserve the historical result and both frozen wire hashes. Project a
separate diagnosis from captured HTTP status, local exit/deadline, selected
response headers and bounded error JSON. Allowlist known provider metadata
values; never persist arbitrary error text, cookies or credentials.
Distinguish provider-reported admission refusal, HTTP error with unknown
origin, local capture failure, and HTTP200 with terminal state unassessed.
Provider statements remain reported evidence, not independent proof.
Historical phase timings unavailable from the capture remain null.
Test the original 429 and two successful HTTP200 captures offline; no
new inference in this correction. Free routes remain research-only.

## Live phase observation qualification

Use native curl write-out numeric timings (TCP, TLS, first response byte,
transfer total); zero or unavailable handshake measurements remain null.
Observe final complete headers and first valid non-error SSE data line
using the existing 50 ms poll, including a final observation after exit.
Observation timestamps are upper bounds, not wire arrival timestamps.
Scan only the first 64 KiB of SSE for timing, independent of raw custody;
absence within that prefix remains unknown. No traces or response content
in phase metadata. Never equate first byte with first model token or
transfer completion with a valid terminal event. Preserve old transfers
and replay exactly. Local success, refusal, and timeout controls precede
any new hosted call.

## Phase-qualified matched attempt

Verify the same curl capture against a loopback-only TLS HTTP/2 fixture
with a temporary trusted certificate (no TLS verification bypass), delayed
SSE and HTTP 429 JSON. Use native negotiated HTTP status, exact raw bytes
and numeric phase receipt; no hosted inference in this control. Archive
reproducible fixture and bounded measurements; do not infer upstream TLS
or model execution from loopback evidence.

For a separately admitted matched pair, retain both original request
hashes, rubric, model and generation ceiling. Use distinct fixed private
attempt roots, compact first to obtain the previously unobserved arm,
expanded second only if compact completes. This is a new bounded pair,
not a retry within the historical partial attempt. Check zero pricing,
remaining quota for the pair and ceiling before dispatch, and recheck
before the second call. No automatic retry or fallback; record incomplete
or unstarted arms. Do not mix the original failed receipt with new
completed results or infer causal speedup from sequential hosted calls.

## Independent NIM matched route

Owner-approved developer-testing route: exact NIM Super profile previously
used by hosted refresh. Preserve original messages, question roster and
rubric. Use native max_tokens 131072, high reasoning, temperature 1,
top_p .95, streaming with usage; no OpenRouter-specific routing fields.
Use qualified curl transport and existing strict stream/answer parser.
Accept a complete diagnostic answer with one reported model ID, either the
requested ID or the previously observed private backend ID; preserve the
identity distinction and require identical reported IDs for comparison.
Other, missing or multiple IDs are incomplete. No assertion about weights.
Fixed distinct private attempt root, compact first; expanded admitted only
on verified compact completion. At most two calls, no retry/fallback.
Catalog recheck before each call; developer entitlement previously
owner-confirmed, actual debit unknown, no new paid service. Freeze exact
wire hashes and profile before dispatch. Compare within NIM only; retain
both historical Particle refusals unchanged. No production admission.
