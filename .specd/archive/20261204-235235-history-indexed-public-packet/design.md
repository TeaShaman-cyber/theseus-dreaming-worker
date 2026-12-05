# Design: indexed public research packet

## Approach

Index candidate locators per allowlisted repository using Session Search's
existing fts_query and SQLite FTS, with a bound of 600 rows per repository.
Collapse branch roots, stratify by month, read at most 12 exact one-message
pages per repository via the existing paged reader, and retain at most four
unique public issue URLs per repository. Explicit exclusion is an exploratory
selection choice, not a checkpoint or proof that an issue did not change.
Preserve private provenance locally and exact projection verification before
and after reading. Keep existing recent mode as default.

A separate preparer accepts only an array of canonical allowlisted issue URLs
(max 28), checks each repository is public, reads only matching issue records,
not pull requests, selects at most two research-labelled issues per repository
by public creation date with deterministic tie-breaks, and admits bounded exact
issue/last-comment excerpts. It records full-body digest, excerpt digest,
source reference, date and omission counts. Reject mismatched issue or comment
locators. No private source mapping, session IDs or raw dialogue enters the
packet. The preparer performs no inference. Use fresh private output directory;
the existing runner handles analysis and provenance. Same frozen request is not
a grant to rerun inference; existing ledger/checkpoint composition remains
responsible for durable admission. No scheduler or new persistence substrate.

## Affected areas

- `tools/agent/select_history_public_refs.py`
- `tools/agent/prepare_history_public_packet.py`
- `test_py/test_history_public_refs.py`
- `test_py/test_history_public_packet.py`
- `docs/history-public-selection.md`

## Testing

Red/green tests for indexed locator bounds, cross-month and branch diversity,
exclusion, stamp mismatch and no text output; public packet allowlist, private
repository denial, mismatched source, deterministic selection and exact digest.
Run existing Python and JS suite, native SpecD validation, and real read replay
with no model calls.
