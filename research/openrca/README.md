# OpenRCA research replay

Historical reports retain exact execution revisions and commands. Current
entrypoints require a dedicated existing absolute RUNNER_TEMP directory
(GitHub Actions supplies this automatically; locally use mktemp -d and export
RUNNER_TEMP). Only its fixed summary.json and tokenizer.json paths are accepted,
and existing outputs are never overwritten. Do not supply shared or untrusted
scratch directories. Delete the scratch directory after verifying the receipt.
Download integrity uses SHA256 for all objects: LFS identities, independently
verified non-LFS blob pins, and the independently checked tokenizer hash.
Git blob IDs remain recorded as provenance, not as a cryptographic trust claim.
No detector, rank, budget or model result has been changed. Hosted pip installs
only binary distributions for this research tokenizer.

Frozen token archive replay additionally binds all eleven daily receipt bytes
to independently read back Git commit 9426296d1f5d8f11d2e98e8cbaef9d3f36cda254.
This covers full/top10 counts not reached by any tested budget. Identical
byte prefixes must have identical sizes and hits. For token budgets the
first overflowing prefix must exceed that budget, but later prefixes are
not assumed monotone under BPE. The frozen receipt verifier is not a generic
verifier for new execution revisions; new runs need separate receipt pins.

Frozen retention evidence: `retention-pins.json` binds each day's span
counts to the original trace archive commit
`efb8a0068af7b1899d7ed2965e227eb997a230e0` and exact byte-budget curves
to `e6083a5f8dd1e68e4aadb892484fe7a8e2c57b0e`. All 22 source daily
blobs were byte-compared with the retained archives. The budget digest
covers the ordered per-row mode/arm budget curves, encoded as UTF-8
JSON with sorted object keys and compact separators; elapsed time and
JSON whitespace are not pinned. Coarse rank curves provide bounds, not
independent proof of exact hits between observed ranks.

Full frozen-archive custody: the retention map also pins exact raw daily
receipt SHA-256 for all metric, trace and byte-budget runs (33/33 original
Git blobs matched). Metric source commit is
`0ad29d7f4f96f3c38c9d909d1ce20dad7d1884f8`; trace and budget source commits
are listed above. Token daily bytes are independently pinned already.
The trace verifier distinguishes its trace and budget inputs explicitly
and checks its metric baseline; the budget verifier checks its trace
baseline too. These exact historical replays intentionally reject even
reformatted daily receipts or changed elapsed time. Fresh CI executions
are separate evidence and use comparison excluding nondeterministic time,
not frozen receipt acceptance. Structural checks still explain invariants;
independent digests establish identity, not scientific truth.
