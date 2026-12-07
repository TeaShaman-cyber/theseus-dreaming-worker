# Scoped report-property comparison (#190 / #97)

The previous blind review reproduced a shared scope error: a new archive
revision was treated as a change of research direction. This offline
diagnostic tests deterministic comparison **after** explicit property
binding. It is not a semantic extractor or a production gate.

The frozen #197 source records and ten nonidentical pairs are reused.
There are 46 author-annotated observations with literal source spans,
exact source hashes and (subject, property, reported role) identity.
The selected property sets are manually specified for each scope.
Three additional narrow controls use the same pairs. They are not
independent cases. Coverage COMPLETE means full supplied source records,
not exhaustive knowledge or complete annotation. NEW_OBSERVATION means
an incoming bound value without a prior eligible binding; it does not
prove a state transition or that the information was historically absent.
Equal normalized values are conditional on the correctness of manual
semantic binding. Literal span validation establishes custody only.

| Scope | REVIEW | UNRESOLVED | SAME_REPORTED_PROPERTIES |
|---|---:|---:|---:|
| Original ten selected knowledge items | 7 | 3 | 0 |
| Three narrow controls | 0 | 0 | 3 |

All seven originally material cases route to REVIEW. The three
nonmaterial full scopes abstain; conservative REVIEW on abstention would
require ten deep analyses, versus nine in the earlier Clef replay and ten
for exact-identity-only. No new full-scope avoidance or time/cost saving
is demonstrated. Do not compare three narrow equalities as three full
knowledge-item skips.

- R04: reported criterion identical, but incoming numerical values and
  explicit scientific qualification not bound. Merge/review/integration
  are new observations for the engineering scope.
- C15: no incoming binding for prior detailed fidelity measurements or
  calibrated-null qualification. Numerical feasibility is not a full
  measurement recap. Engineering acceptance merits review.
- Round5: archival revision differs. Both reports have the same closure
  disposition and no-new-calls/release statements; those are not independent
  observations of execution or absence. The owner-direction property
  remains unresolved because the newer comment reports Alice's proposal,
  not a new owner decision. No revision-only change is attributed to
  the research objective. A missing owner statement neither cancels nor
  independently reconfirms the earlier one.
- Numeric completion and GCP documentation acceptance have report-level
  status changes; new counts/readback are not automatic truth or authority.

The three narrow comparisons concern only R04 criterion, round5 closure
disposition, and round5 no-calls/release statements. All three are equal
at the annotated report level. Scope inclusion is not automatic: it is
provided by the researcher. Incorrect or incomplete annotations remain
possible. This is a conservative conditional comparison, not a held-out
test of NL binding or an alternative to preserving original events.

No external model calls, no production changes. Annotation and scope
construction cost were not measured. Next: use native structured
receipts wherever available, and separately evaluate independent
scope/property binding on unseen records. Never auto-promote a
manually inferred role or normalize a proposal into owner authorization.

Replay: run bind_fixture.py and compare its output with fixture.json;
run compare.py and compare output with comparison.json using the existing
research Python environment. The comparison checks fixture identity,
source custody, original roster and prior Clef receipt.
