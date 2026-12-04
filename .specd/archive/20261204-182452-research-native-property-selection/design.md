# Design: conservative property selection

## Approach

Separate selection from exact lookup. Build a finite catalog of declared
member keys and validated journal failure keys from the trusted packet and
fixed archive. Use the existing lookup to verify candidate evidence. No
value is a matching feature. Match whole English request strings with an
anchored grammar: interrogative/imperative, exact SHA256/member-hash or
KNOWN_FAILURE code property, explicit subject and file/event, optional
ordinal only if unique. Multiple or missing candidates abstain. No arbitrary
path or code interpretation. Compare with a baseline that requires subject,
member/event and hash/code keyword anywhere in text, returning only a unique
candidate. The grammar is not a general natural language parser.

Freeze author-labeled fixture before implementing selector; other declared
members, malformed, compound, negated, out-of-scope and unsupported but
clear paraphrases. Record correct selection, wrong selection, abstention
on supported intent, correct abstention; no independent holdout claim.
Original two questions are separate calibration examples. No LLM dispatch.

## Affected areas

- `research/runs/20261204-native-property-selection/`
- `test/native-property-selection.test.mjs`

## Testing

Verify deterministic replay, exact key provenance, disjoint role/subject,
compound and negative requests, unsupported paraphrases; every selected key
must pass existing lookup. Record all rows, not just aggregate successes.
