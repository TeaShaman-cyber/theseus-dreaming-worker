# Native receipt projection (#190)

A narrow research slice inspired by PyBot's shared input preparation,
Repo Search #265 and Session Search #395. Reuses the existing canonical
dependency digest primitive. No generic text extractor, winner-takes-all
arbitration, model or production runtime changes.

Two previously inspected public result bundles. Fixed exact GitHub revisions
and author-declared member rosters and top-level JSON shapes. The script reads
the PR record and both revisions' complete manifest-listed bytes, verifies Git
blob identity, SHA256SUMS and expected member roster, and recognizes the result
format (case and top-level keys/types, not full scientific schema). It emits
separate content and lifecycle witnesses. Results:

| Bundle | Declared members checked at each revision | Content | Lifecycle |
|---|---:|---|---|
| R04 | 4 | SAME_BOUND_CONTENT | REVIEW |
| C15 | 5 | SAME_BOUND_CONTENT | REVIEW |

Two bundles, nine manifest-listed files plus two manifests at each revision,
22 content reads total, two PR readbacks and one repository visibility
preflight. No external model calls. All listed file bytes matched their
manifest digests; both sets of manifest/member blob identities match.
The content fingerprint intentionally excludes commit identity but binds
repository, directory, scope, adapter, shape and all manifest members.
Both revisions are retained in provenance. A newer PR record establishes
a merge observation, not an earlier open status; prior lifecycle remains
UNKNOWN. A missing bundle does not invalidate separately bound merge
evidence. Neither receipt claims external scientific truth or permission.

The scope is explicitly provided, not discovered. SAME_BOUND_CONTENT is
conditional on the declared dependency set; unrelated new evidence can still
matter. This does not qualify skipping the original full free-text item,
independent discovery or independent first-pass analyses. No claim of
improvement over the prior ten-case Clef benchmark, actual time savings or
economic benefit. Two correlated real examples, not held-out qualification.
No model adjudication or scientific result rerun.

Reproduce: readback.py retrieves the fixed public Git objects with native gh
and verifies the bytes anew. compare with observations.json. verify_archive.py
checks the recorded receipt structure and packet projection offline, not
source authenticity. Raw files remain at the canonical source commits, not
duplicated in this repository. A self-consistent digest is not a signature.
The receipt's admission depends on actual trusted readback. Source paths and
schema declarations are fixed in the research adapter, not model-controlled.

## Native Git object identity

Use Git itself to compute its object identifier rather than implement Git hashing in Python. SHA-256 manifest verification is unchanged. The source readback reproduced the original observation archive byte-for-byte; no security finding was dismissed.
