# Public-record pilot, run 01 — negative result

The first actual publication-safe packet contains four bounded excerpts from
public Session Search project records. The private Session Search dialogue
that motivated selection was not included.

Solar returned six JSON proposals with HTTP 200 / stop and reported cost 0.
The UNKNOWN proposal incorrectly includes competing_explanations and
uncertainty. The strict parser rejected the full set; no field was deleted
and no semantic claim was accepted. The remaining attempt budget (one)
could no longer yield two independent accepted passes. The worker correctly
terminated BUDGET_EXHAUSTED with one call, three journal entries, zero
proposal records, zero work completions, and no source checkpoint writes.
Independent SQL export matched the journal. Disposable PostgreSQL removed.

This evidence is not a successful analysis or a real-history intake gate.
Next candidate should use the same frozen public evidence, explicit
type-specific field constraints, an independent free route, and a budget
that can accommodate one known failure without unbounded retries.
