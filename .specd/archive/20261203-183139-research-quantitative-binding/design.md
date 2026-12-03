# Design: research-quantitative-binding

## Non-goals

No general NLP, automatic source authority, inference calls, production integration or new service.

## Affected areas

- `research/evidence-workspace/quantitative_binding.py` — bounded grammar and replay.
- `research/evidence-workspace/test_quantitative_binding.py` — gold, provenance and counterexamples.
- `research/runs/20261203-quantitative-binding/fixture.json` — frozen cases.
- `research/runs/20261203-quantitative-binding/result.json` — outcomes.
- `research/runs/20261203-quantitative-binding/README.md` — findings.
- `research/runs/20261203-quantitative-binding/SHA256SUMS` — integrity.

## Approach

Exact single-sentence grammar with explicit release revision, latency/p95 metric, comparison or observed point/closed range, decimal and unit. EN/RU known forms only. Fullmatch versus substring search using the same patterns. Exact original text/hash and named capture spans. Numeric conversion reuses quantitative.quantity. Trusted fixture envelope supplies measurement, record identity, role/kind, time, coverage; never infer these from text. Parsed fields do not verify source truth. Unbound claim or observation means unassessed (not absent); complete bindings feed existing quantitative.evaluate. Separate binding correctness and downstream predicate correctness. Unsupported but unambiguous paraphrases have positive semantic gold, ambiguous/negated/hypothetical/quoted/multiple records have null gold. Freeze before implementation, do not tune challenge results. Historical A lacks explicit revision, B2 has it; preserve original strings and distinguish metadata from extracted fields.

## Key decisions

Fixed bounded text length and explicit grammar. No preprocessing that loses source offsets; reject unsupported numbers/units instead of coercion. No generic fallback to model.

## Trade-offs

Authored paired cases, challenge visible to implementer, no independent annotation or representative traffic; no generalization claim.

## Spec impact

No-op deltas.

## Testing

RED/GREEN, exact gold and source spans, malformed inputs, unmatched scope, partial coverage, archive replay.
