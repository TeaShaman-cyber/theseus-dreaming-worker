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
