# Design: bounded candidate disambiguation

## Approach

Reuse verified catalogue and unchanged strict/keyword baselines. Candidate
retrieval on bounded single-line English requests: exact subject aliases,
exact declared file names (not suffix substrings); if both recognized use
intersection; otherwise use recognized subject or member. No recognized
anchor means empty. Retain at most five candidates, otherwise abstain;
no automatic relaxation. Journal candidates require a subject alias.
Freeze a new author-labeled cohort before implementation, with positives,
negation, revision and role mismatch, ambiguous and unsupported requests.
Strict success routes directly; unresolved nonempty candidates form one
batch. Each candidate descriptor contains only ID, subject, role, aliases,
file/member or event ordinal, scope identity (revisions/work identity), not
property values, raw archive or labels. The model may return one listed ID
or UNKNOWN, with brief reason, for each row. Reject entire invalid roster,
foreign ID, duplicate keys, missing terminal or unexpected tool/identity.
Revalidate selected keys with existing deterministic lookup; this proves
custody only, not semantic correctness. Preserve baseline and hybrid rows,
candidate recall over positive intents, conditional selection accuracy,
false selections and abstentions. Report no independent gold or generalization.

## Bounded model study

One call to previously owner-confirmed NIM Super High developer-testing
route, exact prior profile native max_tokens 131072, high reasoning,
temperature 1/top_p .95. Fixed request at most 32768 bytes and 24 rows,
response bounded by existing capture limit and deadlines; no tools, retry,
paid fallback or new service. Require exact catalog model; served ID either
requested ID or previously observed private backend ID; preserve distinction.
Actual debit unknown. Reserve unique private root; incomplete/ambiguous
attempt remains UNKNOWN; no reuse. Source SHA and wire hash frozen in Git
before dispatch. Store sanitized report and terminal receipt; raw stream private.

## Affected areas

- `research/runs/20261204-native-property-disambiguation/`
- `test/native-property-disambiguation.test.mjs`
- `research/evidence-workspace/test_native_disambiguation.py`

## Testing

Candidate boundary and recall, no labels/values in prompt, strict skips,
foreign candidate, duplicate JSON and missing decisions, incomplete stream,
exact request replay; use existing full JS and research Python QA. No
claim of verified model weights, latency savings or production gate.
