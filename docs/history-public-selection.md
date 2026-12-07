# Local history-driven public evidence selection

Issue #134. Operator research tool, not an unattended production source reader.

Run with an explicit accepted local corpus, its matching recovery receipt,
a compatible Session Search checkout and a fresh private destination:

```sh
python3 tools/agent/select_history_public_refs.py \
  --session-search-repo /path/to/session-search \
  --corpus /private/accepted-corpus \
  --receipt /private/accepted-receipt.json \
  --output-dir /private/new-selection
```

The existing Session Search receipt and projection validators verify the
snapshot before and after the read. The existing session reader supplies
bounded pages; only the latest 20 independent conversation roots among 120
recent session rows are sampled. A page is limited to 26 messages and
24,000 characters, with at most two selected project issue links per session
and 18 total. Selection is deterministic for the same snapshot and reader.
An incomplete sample is not a complete source feed or proof of absence.

The output directory is private (0700), with two new 0600 files:

- private-selection.json: local provenance, source fingerprints, page coverage,
  message locator, segment digest and link offset; no raw message text.
- public-refs.json: candidate project issue URLs only. A downstream consumer
  must independently verify repository visibility and fetch public evidence.
  It must not pass private-selection.json to model providers.

No network request, model call, source write, checkpoint advancement,
or canonical-memory update is performed by this command. Snapshot currentness
remains UNKNOWN without fresh authoritative locator verification.

## Real operator witness, 2026-12-05

A locally accepted snapshot was identified by matching the receipt and
decoded SQLite size and digest; another candidate had a mismatched receipt
and was rejected. The bounded read inspected 20 independent sessions
(169,416 characters locally), with seven issue references across three
project repositories. A second execution of this tool on the same verified
snapshot returned the exact same ordered seven references; files had mode
0600. Neither execution of the selector invoked a model.

Separate public-evidence analysis using the existing Pilot2 CLI admitted
12 bounded public issue/comment excerpts from those references. QA-only
records were excluded. Receipt: packet history-public-bd2abde1a055d0e7,
evidence sha256:2e412965b89b14b6458d0c3505e284e6788b36846209925ed68d250c712ccc24.
ERNIE produced two schema/provenance-valid hypotheses; Gemma was rate
limited (429). Both proposals mainly generalized already documented
project principles (integrity versus source completeness; terminal receipt
and readback versus local artifact exactness). They are not demonstrated
novel findings. Result PARTIAL; no durable two-perspective completion or
source acknowledgement. No private message text was sent to either route.

The private selection and captured results are retained on the operator
runtime, not in this public repository. This is a history-directed public
evidence bridge, not direct model analysis of private conversations and
not a scheduled end-to-end worker. Repeated inference on unchanged input
is not part of this tool; the existing checkpoint/ledger contract remains
responsible for that future composition.

## Indexed selection and public packet preparation

Use the same receipt-bound local SQLite without creating another corpus.
The opt-in indexed strategy uses the existing Session Search FTS query
compiler to find bounded exact issue-link candidate messages. It samples
distinct conversation roots across months for each allowlisted repository,
reads at most 12 single-message pages per repository (24,000 characters
each), and returns at most four unique issue links per repository (28
overall). The 600 candidate rows per repository are a bounded recent
window, not a complete historical inventory. Optional explicit exclusion
of previously considered issue URLs serves exploratory diversity, **not**
durable source-version deduplication: an excluded issue may have changed.

```sh
python3 tools/agent/select_history_public_refs.py \
  --session-search-repo /path/to/session-search \
  --corpus /private/accepted-corpus \
  --receipt /private/accepted-receipt.json \
  --strategy indexed \
  --output-dir /private/new-selection

python3 -m tools.agent.prepare_history_public_packet \
  --refs /private/new-selection/public-refs.json \
  --output-dir /private/new-packet
```

The latter command reads only the canonical URL list, not the private
selection manifest or corpus. Anonymous GitHub API requests (no operator
GitHub credential) read repository visibility and matching public issues. It excludes PRs and issues without one of the research title prefixes (`research:`, `research `, `discovery:`, `method:`, `architecture:`),
selects the earliest/latest created research issue per repository (at most
two), and records exact bounded issue body/last-comment excerpts, full-body
digests, source URLs, excerpt boundaries and omission counts. The
PUBLICATION_SAFE request has PARTIAL/UNKNOWN coverage/currentness. Private
dialogue and session identifiers are not sent to model routes. No model
inference is performed by either preparation command. The preparer emits
an **unaccepted** candidate (`acceptedNewEvidence=false`), together with
its exact file SHA-256. The ordinary non-durable runner therefore does
not infer on that candidate. Empty selection is not evidence of absence.

### Operator admission and durable analysis

An authorized operator reviews the public candidate and supplies its exact
SHA-256 explicitly. Use an existing, authorized laboratory ledger connection
through the runtime's governed ephemeral credential route in the
`LEDGER_DATABASE_URL` environment variable; do not put it in a file or
command argument. The caller supplies an envelope on standard input, with `candidate`
containing the exact UTF-8 candidate file bytes as a string, and optional
`routes` containing the route configuration object. The latter contains
only id, provider (openrouter or nous), model, modelFamily and
maxOutputTokens for each of two to four explicitly selected free routes.
A fresh run needs at least two eligible distinct model families.
For example (identifiers are illustrative; fresh catalog validation is mandatory):

```json
{"routes":[
  {"id":"ernie-free","provider":"openrouter","model":"baidu/ernie-5.5-flash-preview:free","modelFamily":"ernie-5.5","maxOutputTokens":16384},
  {"id":"gemma-free","provider":"openrouter","model":"google/gemma-4-31b-it:free","modelFamily":"gemma4","maxOutputTokens":8192}
]}
```

The CLI does not open arbitrary paths supplied in arguments.

```sh
jq -n --rawfile candidate /private/new-packet/request.json \
  --slurpfile route_config /private/free-routes.json \
  '{candidate:$candidate,routes:$route_config[0]}' | \
node tools/agent/run-history-public-packet.mjs \
  --accept-sha256 sha256:REVIEWED_CANDIDATE_DIGEST \
  --max-invocations 3
```

This command binds exact UTF-8 bytes, validates the existing packet schema,
source locators, bounds and excerpt digests, and uses the existing durable
Postgres pooled runner. It checks persisted work with zero inference
budget first. Completed work is returned without catalog access or new
inference; a partial result can resume only through remaining distinct
eligible attempts. Total work budget is four attempts. Fresh exact free
catalog membership/pricing is required before dispatch; no paid fallback.
The CLI does not create databases or provision credentials. Use
`--max-invocations 0` for zero-inference recovery. Use the strictly
read-only projection below when recovery must not write. Budget exhaustion
or unknown execution state must not be bypassed with a new work identity.
The result is a derived proposal, not accepted knowledge. Exact work
identity protects replay of an identical packet; overlapping sources in
different packets still require separate source-level admission policy.
The operator step does not authorize unattended private source access,
canonical promotion, or production scheduling.

### Exploratory December 5 operator witness

A time-stratified 48-conversation page sample across eight months read
1,019,357 characters locally and selected five additional public references
from two repositories. The separate index-directed sample, explicitly
excluding those five and references from earlier experiments, read 80,114
characters locally and selected 21 additional references across seven
repositories. These different selection populations are descriptive
observations, not a matched recall/efficiency benchmark.

The implemented indexed CLI reproduced the exact 21-reference set and
80,114-character count on the same verified snapshot, without inference.
The public preparer generated a separate request of 16 excerpts across
five repositories, packet indexed-public-510891b3f21c5553. Pilot0
PROCESSED, zero model calls, all excerpt digests verified; selection cap
omitted three issues and research-title filtering omitted ten.

Earlier in the exploratory run, the combined 26-reference roster was
filtered to eight research issues across five projects (15 excerpts,
26,519 characters); packet diverse-public-2eb7d3fab7a47afd. ERNIE
generated three provenance-valid candidate hypotheses (14,974 reported
tokens); the distinct Step route failed HTTP 400. Result PARTIAL, no
durable two-perspective completion or canonical write. A specific
candidate links Tempo's observed 2048-character root-payload clipping
with potential bias in cross-backend trace clustering and missing-output
correlation (Model Usage Lab #22 and Math Research Lab #24). The latter
is an analogy, not independent causal evidence. A matched trace
comparison stratified by clipping and capture eligibility could
distinguish the effect. Another candidate tests the effect of displaying
statement-only corpus authority labels on unsupported proof-like claims
(Repo Search #34, Research #89); novelty not established. The third,
admission-field prompts versus completion-budget increases, remains
speculative. Do not equate any of these hypotheses with accepted
research findings.

All private selection locators and exact captured run artifacts remain
on the operator runtime; the experiment directory occupies about 320 KB.
No private egress or additional corpus copy, no new database, no scheduler
or production deployment.

### Durable public pilot, December 5, 2026

The public-preparation boundary was corrected after PR #214 review:
candidate indexed-public-3049eab4025e8548 (four actual anonymous public
excerpts from two projects) returned Pilot0 NO_DATA and zero inference
calls before explicit admission. Preparation no longer asserts acceptance.

A new indexed selection excluding all previously considered references
found six links across four projects, but the research-label filter left
one project. A deterministic union of previously unprocessed candidate
links and these new links, excluding the 22 already analyzed issue URLs,
gave 21 candidates; ten excerpts from five issues across four repositories
passed the research filter. Packet indexed-public-95dcef0bead34239;
candidate SHA-256 8be9cf0fb931da509fd2cf8aeef4f4e1bee57bf0eeed8bcdbe89363ce655d739.

The existing Neon project was verified free, and an isolated laboratory
branch live-public-134-v1 was created from its existing schema
(0.25 CU endpoint, no production change). Existing runtime role and
actual pooled Postgres journal were used, not a new storage implementation.
Work sha256:e89d3fd1c20efa8038db94ec5d47284bc5e606843699e33bf6d7f62882a7ddba.

- ERNIE: VALIDATED, one evidence-linked hypothesis.
- Solar: HTTP 400, known failure.
- Nemotron Lightning: INVALID_SCHEMA, known failure.
- Continuation, Gemma 31B: HTTP 429, known failure.
- Replay with positive invocation budget: BUDGET_EXHAUSTED, zero attempted
  passes, exact prior journal prefix preserved, four START events and one
  VALIDATED event confirmed by fresh database readback. No work completion,
  no canonical write or source acknowledgement.

The validated candidate connects usage-window exhaustion with the
Observatory's event-time vs observation-time distinction: repeated limit
responses might be observations of one exhausted window rather than
independent intensity signals. It proposes comparing last-successful-call
timing and uncached-input pressure against first-limit time, raw repeated
limit counts and token totals (Model Usage Lab #1, Observatory #13).
The proposed timing rule is a hypothesis, not a verified exhaustion time;
the last success and first limit bound an interval, and hidden work or
other account state may affect it. Novelty is unverified. The partial
journal is retained in the named lab branch; exact captured local
artifacts occupy about 152 KB, without a new corpus copy. Four dispatches
used catalog-listed zero-price routes; actual billing was not independently
reconciled. No further inference is permitted on this exhausted work.

### Discussion readback

A partial pass can be worth discussing even when a second independent
model is unavailable. The operator can obtain the validated proposals
directly from the existing pool journal without executing inference or
attempting completion recovery:

```sh
jq -n --rawfile candidate /private/new-packet/request.json \
  '{candidate:$candidate}' | \
node tools/agent/run-history-public-packet.mjs \
  --accept-sha256 sha256:REVIEWED_CANDIDATE_DIGEST \
  --max-invocations 0 --readback
```

The report contains exact proposal fingerprints, source references,
model identity, typed failures and remaining attempt budget. The journal
hash chain and provenance are replayed; a complete result must agree
with independently read durable completion. Partial or unknown execution
is not a committed completion. The report excludes reservation owner
tokens and raw input evidence bodies. It is not a novelty or truth
assessment and does not publish or promote proposals.

Real readback, 2026-12-05, branch live-public-134-v1: work
sha256:e89d3fd1c20efa8038db94ec5d47284bc5e606843699e33bf6d7f62882a7ddba,
journal tip sha256:9057ca7c90c572e4152df7c8cea9af8355985660ad032e151c1d66d833b74c61.
PARTIAL, four attempts, one validated perspective, three failures, zero
remaining attempts, no completion. Exact ERNIE candidate and receipt
matched the earlier independent journal witness; proposal fingerprint
sha256:758a3c38a388a07984353535b65770dd66c9829921cad853117bc9add5101002.
Zero model calls, zero canonical writes. The report occupies only a few
kilobytes. No new corpus copy or cloud branch.

### Canonical identity and final dispatch guard

The exact candidate bytes still require an explicit SHA-256 admission.
Validated evidence is ordered by unique ASCII sourceRef with a fixed
field layout and deterministic packet label. Permutations and arbitrary
packet labels cannot create a fresh work identity for the same evidence
and task. Distinct content remains distinct work. This is not a
source-level novelty ledger for overlapping batches.

The original catalog retrieval fixes its expiry. The actual inference
callback refuses a dispatch once that deadline expires, even if a durable
START was delayed. In that case the existing journal conservatively
preserves unresolved execution, not a fictional provider response;
no automatic retry. A callback-entry attempt count is not proof of
physical network dispatch.

The actual earlier public run (work e89d3fd1..., branch live-public-134-v1)
retains its original identity: the complete read-only discussion report
after this change is byte-identical to the previous report. Zero model
calls, zero canonical writes.

## Cloud-native public discovery preview (#134)

`discoverPublicPacket` in `src/dreaming/public-source-discovery.ts`
is the portable Node-side read-only selection stage, not a model call.
By default it examines the existing seven allowed project repositories;
a trusted caller may narrow the set. It verifies public repository
identity and visibility via anonymous GET, considers at most 20 recently
updated issue-list entries per repository, excludes PRs and non-research
titles and previously supplied issue roots, then chooses at most one
issue per repository with deterministic update-time/issue-number ordering.
The issue body and optional last comment are separately hashed and clipped
using the existing excerpt limits. At least two repositories must be
represented. List coverage is intentionally PARTIAL/UNKNOWN, not a
complete source or Session Search delta.

The fixed researcher prompt is shared by the existing Python preparer
and Node discovery through `config/public-research-task.json` without a
prompt change. Discovery returns the exact unaccepted candidate bytes,
digest and source manifest; the existing explicit admission and journal
remain separate. A candidate does not itself dispatch a model.

Bounds: at most three anonymous GETs per configured repository, 1 MB
per response, 12 s per GET and 90 s total network deadline. No
credentials, arbitrary URL input, redirect or automatic retry. A failed
acquisition returns a typed failure without a candidate; insufficient
cross-repository coverage does not authorize inference. A caller-supplied
prior-root exclusion set is not persistent autonomous source custody.

This is the selection component of a future cloud cycle. No new public
endpoint, private Session Search reader, unattended admission, schedule,
production deployment or canonical promotion is established by this change.
The operator still controls explicit admission of the exact candidate.

Read-only real-data witness (2026-12-05): the Node selector considered all
seven allowed repositories, excluded 44 previously supplied public issue
roots, and made 16 anonymous GETs. Four excerpts from two previously
unselected issue roots (Model Usage Lab #25 and Theseus Research #154).
Candidate sha256:b1792bb8d044067a74c07f55e97af5a2bafb2127354dd84c22bfe2f9e7b24d81;
prospective work sha256:3294bf62d50abd9eecce2cb0fcad795e92cfbf64e639e2add1035b42b7a08988.
Exact evidence hashes and admission compatibility checked locally; no
model call or journal write. This is a development-shell witness, not
yet a Vercel runtime witness. Only two repositories contributed in the
bounded list window; wider history coverage and scientific value are
not established.

### Persistent unaccepted public candidate custody (#134)

The portable discovery composition now supports storing the original
candidate string in the existing laboratory PostgreSQL ledger through
`createPostgresPublicCandidateStore` and `discoverAndStagePublicCandidate`
from `src/dreaming/public-candidate-postgres.ts`. A separate migration,
`infra/postgres/dw_public_candidates_v1.sql`, defines an append-only
digest-keyed table with the existing laboratory runtime role.

After independently authorized migration of the laboratory database,
a trusted discovery invocation stages a successful candidate and returns
its digest only after exact fresh readback. A second invocation can read
the exact original bytes by that digest using a new store instance and
pass them to the existing explicit public-admission runner. Discovery
does not grant admission, call a model, create a work reservation or
advance source progress. The operator must still review and explicitly
admit the exact digest. Missing candidates return null; corrupt or
unavailable storage throws a typed error, not a false absence result.
Ambiguous insert acknowledgement is resolved by fresh readback only.

This increment stores exact candidate evidence excerpts; the full-body
discovery manifest is not yet persisted here. Source-version exclusion,
pending candidate enumeration, endpoint wiring, scheduler, and real
private source access remain separate. No migration or runtime deployment
is performed by the adapter.

### Restart-aware public selection

`discoverNextPublicCandidate` composes the existing candidate store,
verified public journal readback and bounded discovery. It derives an
identity for each exact set of included issue/comment excerpt references
and hashes, grouped by issue within one candidate. Only a verified
validated perspective for the fixed research task contributes; a staged
candidate, known failure or unresolved execution does not by itself
establish analyzed coverage. A validated single baseline counts as
analyzed input, not a completed independent pair or established truth.

The pilot scans at most 64 stored candidates (an additional row signals
PUBLIC_HISTORY_BOUND); corrupt or unavailable history stops discovery
rather than returning an empty exclusion set. A previously analyzed exact
excerpt set is skipped in favor of the next ranked issue; changed
included text or a changed comment identity stays eligible. Discovery is
still bounded to 20 list entries per repository, with at most three
comment reads per repository (five GETs including metadata/list). The
operator's explicit root exclusion list is independent. Coverage remains
PARTIAL/UNKNOWN; changes outside the included excerpts may be invisible.
Pending candidates can be rediscovered, but exact storage and journal
identity protect replay. This is a bounded pilot, not an unbounded
historical index or a concurrent source-admission lock.

An isolated PostgreSQL 17.12 integration witness
(`qa/postgres/public-source-version-integration.mjs`) used synthetic
GitHub responses and one local synthetic inference callback. Independent
store instances recovered the pending candidate, then excluded its
verified analyzed versions, selected a second issue, and rediscovered
the first issue after an excerpt change. No external model call or live
database migration was performed.

### Stored digest baseline composition

The trusted runtime can invoke `discoverNextPublicCandidate` for selection
and independently invoke `runStoredPublicBaseline` with the explicitly
admitted digest. No packet copy is needed in the execution invocation.
The latter verifies exact stored bytes and delegates to the existing
readback-first public baseline. Without an eligible route it is readback-only;
missing storage returns NOT_FOUND and corrupt/unavailable storage stops.
A digest identifies content, not an authorization token. The protected
runtime must independently establish operator admission and route eligibility.
No HTTP endpoint, scheduler, cloud deployment or new authority is introduced.
The existing heavy PostgreSQL lane exercises the composed restart and replay.

### Operator recovery of staged candidates

The bounded `listCandidates()` read-only adapter returns exact digest/bytes
pairs for the at-most-64-row pilot ledger, validating every pair before
returning it. This gives an operator a reconciliation path if a process
commits a candidate but stops before returning its digest. The list is not a
pending/analysis status, does not establish novelty or admission, and cannot
invoke inference. A bound overflow, corrupt row or unavailable read fails closed. Use the
read-only `tools/agent/recover-public-candidates.mjs` command with the existing
`LEDGER_DATABASE_URL` to list digest/metadata pairs, then pass one digest with
`--digest` to recover the exact candidate bytes. On Node 22.13–22.17, native
TypeScript stripping must be enabled explicitly; the flag remains accepted on
Node 22.18 and later:

```sh
theseus-run node --experimental-strip-types tools/agent/recover-public-candidates.mjs
theseus-run node --experimental-strip-types tools/agent/recover-public-candidates.mjs --digest sha256:<64-hex-digest>
```

Neither command admits or executes a candidate. The existing database role
already has SELECT authority; no new role, table, endpoint or scheduler is
added.


### Tracked Vercel Preview operator route

The existing SSO-protected Vercel Preview route is now represented by tracked
source at api/pilot.ts, composed through src/runtime/vercel-pilot.ts. It
retains the existing /api/pilot path and the probe, readback, and run actions,
and adds discover.

The 44 historical public issue-root exclusions are versioned in
config/public-discovery-exclusions.json; they were recovered from the exact
prior discovery deployment, not reconstructed by guesswork. Optional request
exclusions are additive only. Discovery uses discoverNextPublicCandidate,
stages exact unaccepted bytes by digest, and reports zero model calls.
Readback requires the exact digest and returns the candidate plus verified
journal state. Neither operation invokes a model.

Run requires operatorApproved: true and the exact staged digest. The route
loads candidate bytes from PostgreSQL and delegates to the existing
readback-first baseline. It accepts no caller-provided candidate or model route.
The only eligible route is the existing pinned
baidu/ernie-5.5-flash-preview:free OpenRouter route, after key metadata,
unique catalog entry, all-zero pricing, free allowance and future
PILOT_EXPIRES_AT checks. The expiry applies to inference; safe probe,
discovery and readback remain available after expiry. A stale expiry returns
EXPIRED before key/catalog requests or model inference.

The existing project remains SSO-protected, Node 22, Frankfurt (fra1) and
300-second maximum function duration. Deployments are built to
.vercel/output and sent explicitly to Preview with --skip-domain; no
production alias, public share link or new credentials are created. A live
probe must establish that dw_ledger.public_candidates exists before
discovery. If the table is absent, stop and obtain separate authorization for
the live migration/grant. Candidate staging and inspection do not authorize
inference; the user must separately approve the exact digest after reviewing it.


The Vercel build is intentionally API-only. The ordinary Vercel builder
produced JavaScript with unresolved TypeScript import extensions. Instead,
npm run build:vercel-preview creates a fresh Build Output API directory
with a self-contained CommonJS bundle, using esbuild 0.28.2 already present
in the lockfile. No environment download or shared dependency install is
performed by this build command. Existing output is not overwritten.
The isolated build test loads the resulting handler outside the repository,
without NODE_PATH or service bindings, and verifies the fail-closed route.
Deploy only the checked prebuilt output to the existing protected Preview.
