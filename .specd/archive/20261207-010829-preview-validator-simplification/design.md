# Design: preview-validator-simplification

## Affected areas

- `src/runtime/vercel-pilot.ts` — exact digest, record and eligibility validation; action parsing.

## Approach

Keep anchored exact-length digest regex, remove redundant length guard, consolidate record/null handling and invalid key JSON classification. Enforce the fixed free model suffix at compile time, and make the eligibility reason mandatory for every failure. Missing request URL remains unable to select an action. No change to externally visible actions, provider access or inference policy.

## Testing

Existing mutation survivors motivate behavior-preserving refactoring. Check digest boundary and null metadata cases, absent URL, exact pinned model, fail-closed eligibility, local HTTP bundle, type checking and native QA. Hosted mutation testing remains the independent acceptance gate.
