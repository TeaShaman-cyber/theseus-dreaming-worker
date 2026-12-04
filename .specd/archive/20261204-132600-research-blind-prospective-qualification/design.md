# Design: prospective blind assessment qualification

## Non-goals

No retrospective exception, changed historical grades, extra paid route,
automatic consensus, production gate or human gold.

## Affected areas

- `research/runs/20261204-refresh-blind-adjudication/judge.py`
- `research/evidence-workspace/test_refresh_blind_adjudication.py`
- `research/runs/20261204-refresh-blind-adjudication/qualified-repeat/`

## Approach

Remove caller-selected CLI paths. Use fixed private owner-owned attempt
directories for historical verify and new repeat; reject symlinks,
nonregular capture files, incorrect ownership and public permissions.
Retain existing exclusive reservation and no-retry behavior. Bound reads;
preserve malformed/incomplete transport evidence rather than accept it.
Freeze exact same blind request and source code before dispatch; do not
send key or prior grades. One literal free Particle request only, with
current catalog and quota checks and prior native ceiling/deadlines.
Archive new result separately and compare against historical assessment.
Historical run remains unqualified, including its original execution SHA.
The new stage is a repeatability check, not a second independent family.

## Key decisions

Prospective lifecycle before implementation and inference. No rewriting
old lifecycle metadata. No exception inferred from user continuation.

## Trade-offs

Repeat costs quota and time but tests reproducibility and stage controls.
Checkpoint/load unknown; same cohort, same evaluator, different realization.

## Spec impact

No-op deltas.

## Testing

Reject arbitrary CLI roots without network, enforce private regular file
custody, existing negative parser cases, raw historical replay parity,
frozen request identity, full QA before the new dispatch; readback and
exact-head CI/Codex/Sonar after.

## Observed disposition

Source 2567bad7e937752e52177038ff1fe2019ac59624 was frozen after prospective
validation and 258 tests. The one repeated request completed and its raw
readback matched. Historical execution remains unqualified. Repeat overall
judgments agree 20/20, three component scores differ, and both prior
wrong-scope action approvals recur. No independent human gold or production
admission. Final archive and PR gates remain separate from this observation.
