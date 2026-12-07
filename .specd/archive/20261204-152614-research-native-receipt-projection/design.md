# Design: native receipt projection

## Non-goals

No general NL extraction, scientific truth or production gate. No new
model, service, dependency, external publication or authority change.

## Affected areas

- `research/evidence-workspace/native_receipts.py`
- `research/evidence-workspace/test_native_receipts.py`
- `research/runs/20261204-native-receipt-projection/`

## Approach

Use fixed public R04/C15 manifest rosters and known JSON top-level shape.
Read original Git blobs at reviewed head and merged commit; verify length,
Git blob identity and all SHA256SUMS members. Preserve exact revision and
manifest/member digest witnesses; compact receipts retain locators, not
duplicated source payloads. Validate JSON shape, case and types before
emitting a content observation. This is format recognition, not scientific
validation. Reuse dependent.digest for a scoped dependency fingerprint,
including adapter version, repository, directory, role, case, complete
manifest and all members. Do not include commit SHA in content fingerprint;
retain it in observation provenance. Compare exact scope and fingerprints.
Changed compatible bundle => REVIEW; missing, partial, mismatched role or
schema => UNRESOLVED. Equal compatible complete bundle => SAME_BOUND_CONTENT
only, no authority to skip independent discovery or model first passes.
Separate lifecycle evidence: current merged PR receipt and earlier result
report; no inference that earlier PR status was open just because a report
omitted merge. New merge observation merits review, with exact head and
merge binding. Both observations survive; no winner selection.
Real cases use explicit author-declared bundle scopes; not equivalent to
previous full natural-language items. Counterfactual negative tests for
changed/missing member, bad digest, wrong role/schema, partial and extra
evidence. Compare costs only as descriptive logical operations.

## Key decisions

Fixed narrow adapter, no generic NLP engine. Reuse content identity rather
than rebind semantic claims. No cross-scope denominator substitution.

## Trade-offs

Historical Git objects are read-only source references; offline receipt
replay checks structural consistency, fresh source verification requires
readback. Only two correlated real bundles; no automatic scope discovery.

## Spec impact

No-op deltas.

## Testing

TDD on pure projection and comparison; full research unittest suite;
manifest byte verification at fixed refs; archive replay and exact-head QA.

## Observed disposition

Both native public bundles re-read at fixed head and merge commits;
nine members and two manifests matched across revisions. Exact content
comparison SAME_BOUND_CONTENT, lifecycle separately REVIEW in both
cases. Prior lifecycle unknown, separate discovery remains required.
Regression test exposed coupling of lifecycle to content completeness;
fixed to preserve bound lifecycle observation when content is partial.
No automatic scope discovery, model calls, scientific validation or
whole-item reuse qualification. Offline archive replay checks consistency;
source authenticity requires actual readback.
