# Design: preserve alternative interpretations

## Approach

Reuse verified native catalogue, exact constraint filter and lookup. Input is a bounded author-supplied structured envelope, not inferred natural language: origin CALLER_TYPED or PROPOSED, roster DECLARED_COMPLETE or UNKNOWN, 1–8 distinct branch IDs. BOUND branches have explicit conjunctive constraint, property and optional exact member; UNRESOLVED branches have a reason and no fabricated constraints. Unknown/malformed fields or duplicate IDs reject the envelope. Each bound branch retains zero, one or multiple supported keys; zero means NO_SUPPORTED_KEY within this catalogue, not false or nonexistent. Do not drop unresolved or empty branches or rank by confidence.

Return diagnostic union of supported IDs and branch receipts. Conditional common key only when the declared roster is complete and every branch is bound with exactly one identical key. This is a result relative to the supplied branches and verified catalogue, not evidence that the branch roster is semantically complete. PROPOSED envelopes remain provisional even if all branches agree; no automatic execution or promotion. Do not collapse distinct keys with identical property values. Verify chosen key with existing exact lookup. Baseline first singleton branch in supplied order (skipping other branch types), and a common-intersection heuristic over nonempty supported branches. These baselines are deliberately diagnostic, not endorsed policies.

Freeze author-labeled structured cases and expected branch states before implementation: same key across revisions, competing subjects, unsupported role, unknown revision, unknown/partial roster, unresolved branch, multiple keys including singleton intersection, journal event and mixed properties. Evaluate exact branch outcomes, conditional common-key correctness, premature choices and order sensitivity; keep origin separate from computed agreement. No independent holdout or automatic NL binding claim. Replay C21 as a manually supplied two-branch envelope; prior parser output remains unchanged. No model calls.

## Affected areas

- `research/runs/20261204-native-property-alternatives/`
- `test/native-property-alternatives.test.mjs`

## Testing

RED/GREEN, malformed envelopes and duplicate branches, no mutation, reversed branch order, unsupported and unresolved distinct, same key across revisions, same value different identity, unknown roster, proposed origins never authoritative, exact replay and full JS suite. Report measured results only.
