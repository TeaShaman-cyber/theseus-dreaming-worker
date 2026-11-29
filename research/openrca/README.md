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
