# Design: bounded text alternatives

## Approach

Reuse bind() and resolve(). A bounded single-line English grammar comprises one or more complete explicit scope/revision/ordinal clauses separated by comma + or [alternatively], followed by a comma and one exact shared property request. Split at the final comma only when its suffix fully matches a supported property request (give/return the member hash of exact filename; return/give the failure code). Each clause must match the existing binder completely, not just its prefix. Keep exact source offsets and unresolved chunks. Normalize only initial letter of each clause for existing binding. Reject oversize, ambiguous tail or excess branches as unresolved. Every generated envelope is PROPOSED with roster UNKNOWN even if syntactically complete. No semantic authority or inferred completeness. No model calls.

Compare first-clause binding (same tail, old binder on whole input) with multi-clause proposals on a fresh author-labeled cohort. Score unique exact typed branch descriptors as matched, missing and extra; separately label explicit unresolved chunks and count syntactic coverage. Keep negative/compound, implicit subject, abbreviated revision and role contrasts in cohort. Gold is author-labeled, not independent. Preserve repeated occurrences in witness output even when descriptors identical. Pass envelopes to existing resolver; verify no unconditional/common key or authority. Do not equate exact syntax with general natural-language understanding.

## Affected areas

- research/runs/20261204-native-text-alternatives/
- test/native-text-alternatives.test.mjs

## Testing

RED/GREEN, exact source spans, complete explicit disjunction, unsupported branch, unknown roster, malformed tail, bound lengths, duplicate occurrences, replay and full JS QA.
