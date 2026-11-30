# Design: explicit-runtime-string-order

## Non-goals

No locale collation, fingerprint migration, model selection policy, authority or inference changes.

## Affected areas

- `src/compare-code-units.ts` — pure string comparator.
- `src/dreaming/source-batch-receipt.ts` — explicit canonical object key order.
- `src/dreaming/source-handoff.ts` — explicit fixed ASCII key order, separate code-point ID order unchanged.
- `src/dreaming/dry-run.ts` — explicit packet key order.
- `src/mastra/gateways/provider-config.ts` — explicit deduplicated model-ID order.
- `test/runtime-string-order.test.mjs` — independent legacy serializer and ordering witness.
- `tools/ci/studio-smoke.mjs` — distinguish string CLI argument from absent argument.

## Approach

Use a typed comparator with the same relational string comparison as ECMAScript default sort. Existing serializers and model ID filter supply strings only. Keep the existing Python-compatible handoff ID comparator untouched. Test ASCII, numeric-looking keys, combining characters, astral and unpaired surrogate strings. Preserve absence, whitespace and explicit model configuration in bundled smoke.

## Key decisions

Preserve historical hash values, not natural-language alphabetical order. No change to existing frozen artifacts or rule settings.

## Trade-offs

A tiny pure runtime helper avoids duplicated sorting logic. Keep it in runtime source, not QA scripts.

## Testing

Existing source, dry-run and provider tests plus independent legacy witness; lint, typecheck, SpecD and canonical hosted QA including mutation and bundled smoke.

## Spec impact

Deterministic sufficiency precedes additional model work; recovery handoff and acknowledgement candidate contracts unchanged.
