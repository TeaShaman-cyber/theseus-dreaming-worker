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
