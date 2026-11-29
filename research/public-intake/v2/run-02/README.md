# Public-record pilot v2 — committed with recovered verification

The same four public source excerpts were analyzed with explicit type-specific
field constraints and one reserve attempt. ERNIE and HY4 yielded four valid
proposals each. Solar was rejected for mismatched evidence references/hashes.
Three free physical calls, reported cost zero; no private transcript egress.
The worker committed one work completion with eight derived proposals.
The original experimental process exited 1 after commit because it compared a
full Pilot1 receipt against the deliberately reduced journal receipt projection.
This failure is retained verbatim, not rewritten as an uninterrupted pass.

An independent verifier replays the raw outputs through the production parser,
checks every journal entry, completion, reservation, membership and proposal
against the independent SQL export, and reproduces the original Solar rejection.
A fresh disposable PostgreSQL restored from the exact exported rows yielded
ALREADY_PROCESSED with zero inference; all restored table rows remained unchanged.
Both disposable databases were removed.

Offline verification: node research/public-intake/v2/verify.mjs research/public-intake/v2/run-02
No source checkpoint advanced: this is an operator-selected public-record
experiment, not private-history admission or a complete accepted-source delta.
