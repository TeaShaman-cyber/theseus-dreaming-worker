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
selection manifest or corpus. Native gh reads repository visibility and
matching public issues. It excludes PRs and non-research-labelled issues,
selects the earliest/latest created research issue per repository (at most
two), and records exact bounded issue body/last-comment excerpts, full-body
digests, source URLs, excerpt boundaries and omission counts. The
PUBLICATION_SAFE request has PARTIAL/UNKNOWN coverage/currentness. Private
dialogue and session identifiers are not sent to model routes. No model
inference is performed by either preparation command. The existing
`tools/agent/run-pilot2.mjs` accepts this request and a separately verified
bounded model route configuration. A freshly prepared request is not
proof of new source evidence or authorization to repeat an inference;
durable source admission/checkpoint and unattended source authority remain
separate. Empty selection is not evidence of absence.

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
