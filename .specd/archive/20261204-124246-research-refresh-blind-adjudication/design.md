# Design: blind refresh adjudication

## Non-goals

No production gate, automatic consensus, paid route, private records,
or human gold claim.

## Affected areas

- `research/runs/20261204-refresh-blind-adjudication/`
- `research/evidence-workspace/test_refresh_blind_adjudication.py`

## Approach

Send only frozen public paired packet to a different model family, no
author rubric, labels, key or tools. One literal free model request with
live quota and price checks, no retry. Preserve raw capture and freeze
judgments before joining the arm key. Validate exact roster and witness
substrings, not semantic entailment. Compare independent model criteria
against frozen author grades without changing either. Preserve
disagreements, including shared scope error. Report accounting separately.

## Key decisions

Particle-1 is a second-family model reviewer, not an independent human
annotator or exact-rubric oracle. The observed one-batch result is a
research witness. SpecD and regression tests were prepared retrospectively;
they do not retroactively qualify the initial dispatch.

## Trade-offs

Answer length may reveal treatment. Different grading criteria and unknown
hosted checkpoint. One batch does not establish statistical independence.

## Spec impact

No-op deltas.

## Testing

Archive hashes, deterministic replay, reject missing/duplicate judgments,
fabricated witness and nonboolean scores, existing full QA.
