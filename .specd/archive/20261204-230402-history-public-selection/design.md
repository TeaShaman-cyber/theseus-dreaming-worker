# Design: history-public-selection

## Approach

Explicit local corpus directory and accepted recovery receipt; delegate receipt and decoded projection validation, bounded ordered reads to Session Search at a caller-selected checkout. Enumerate at most 120 recent session rows, collapse branch variants, read one bounded page from at most twenty independent sessions. Extract at most two allowlisted complete canonical GitHub issue URLs per session and eighteen unique URLs total. Never fetch network content or pass message text to the worker. Store private exact locator, segment digest, offset, source coverage, accepted-set/projection identity in private directory; separate URL-only candidate list is not proof of repository visibility or source completeness. Check stable read stamps and verify snapshot bytes again before writing. Require a fresh output directory; no overwrites or claim of acknowledged source work. Downstream public retrieval must independently verify visibility. No new runtime or model scope.

## Affected areas

- `tools/agent/select_history_public_refs.py`
- `test_py/test_history_public_refs.py`
- `docs/history-public-selection.md`

## Testing

Red/green tests for project URL allowlist, incomplete boundary, branch diversity, per-session and overall bounds, deterministic ordering, no raw body in outputs, and exact snapshot identity. Run repository Python and JS tests and SpecD structural validation. Replay real read with no inference. Report limitations rather than claim deployment.
