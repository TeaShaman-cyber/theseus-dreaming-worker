# Design: scoped property comparison

## Non-goals

No automatic text extraction, memory admission, production gate, new
provider or authority inference. No numerical claim that manual binding
saves total pipeline cost.

## Affected areas

- `research/evidence-workspace/scoped_properties.py`
- `research/evidence-workspace/test_scoped_properties.py`
- `research/runs/20261204-scoped-property-binding/`

## Approach

Use the ten frozen nonidentical record pairs of #197 and three narrow
property controls. Annotate report-level values manually with exact source
spans, source identities and evidence roles. No label in comparison input.
Scope specifies the required property identities and compatible role.
For each side accept only exact eligible observations; absence, incompatible
role, conflicting values or incomplete packet coverage never establish
equality. Equal known values => SAME; different known values => DIFFERENT;
incoming known without prior eligible value => NEW_OBSERVATION (not a
proven state transition). Conflict => UNRESOLVED. Overall compare:
a known difference/new observation merits REVIEW; all required fields
SAME yields SAME_REPORTED_PROPERTIES; otherwise UNRESOLVED. Neither
is production permission. Keep unresolved fields even when another
property merits review. Never treat an unrelated changed revision as
a change to research intent. Distinguish reported owner decision from
reported Alice proposal. R04/C15 full scientific scope must include
measurements, not just unchanged qualification. No omission-based reuse.
The narrow controls are diagnostic, not equivalent to the full knowledge
item. Compare conditional coverage and conservative review routing to
the frozen labels and old Clef results; no independent annotation.

## Key decisions

Source span validates literal custody, not semantic binding. All values
and required property sets are author supplied. Reported facts are not
verified real-world facts. Preserve exact replay as separate upstream
deduplication; no new model calls.

## Trade-offs

Annotation cost unmeasured, incomplete property taxonomy and no independent
ground truth. Unknown remains unknown.

## Spec impact

No-op deltas.

## Testing

Exact source spans and keys, same/different/new observations, missing
or conflicting values, role mismatch, scope isolation and incomplete
coverage. Full repository research QA and reproducible archive.

## Observed disposition

46 manually bound observations, ten original scopes and three narrower
controls. Seven original scopes route to REVIEW, three UNRESOLVED, zero
full-scope equality. All three narrow comparisons have equal reported
values; they do not prove whole-item reuse. Round5 owner direction
remains unresolved despite unchanged closure disposition statements.
No new full-scope avoidance beyond exact identity; the previous Clef
replay avoided one semantic review. No external model calls, no measured
annotation cost or automatic extraction quality. 267 research tests
passed; comparison and source-span custody replayed.
