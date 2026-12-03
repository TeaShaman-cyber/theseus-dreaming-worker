# Conservative quantitative text binding (#186)

Offline research follow-up to #184. Fixture frozen before implementation at
7f68f7503575d086e0850c9d3c25f53cb92698e6; SHA256
bb398cf4b2c2b2f03230d877978cc2ace3e1cebf568ef2af5c42acc7f16a0d56.
No model calls, new dependencies or production changes.

Known bilingual whole-record grammar recognizes explicit release revision,
metric (p95 or latency), comparison/observation, decimal quantity and
unit (s/ms/us, с/мс/мкс). The original text, its UTF-8 SHA256, exact
capture spans and whole-record span are preserved. Point observations
become singleton intervals; the existing exact #184 operator handles
quantity validation and predicate evaluation.

A negative control uses the identical grammar in substring-search mode,
taking its first match. It is not a proposed production fallback.
No text confers authority; trusted synthetic envelope supplies receipt
kind, role, time, measurement identity and coverage. The release subject
is fixed by the grammar. No binding means unassessed, not evidence absence.

## Frozen record diagnostic

| Cohort | Records | Exact | Missed binding | Valid abstention | Unsafe acceptance |
|---|---:|---:|---:|---:|---:|
| Development, full | 12 | 12 | 0 | 0 | 0 |
| Challenge, full | 44 | 11 | 7 | 26 | 0 |
| Historical, full | 16 | 0 | 8 | 8 | 0 |
| Total, full | 72 | 23 | 15 | 34 | 0 |
| Total, substring | 72 | 23 | 15 | 18 | 16 |

Neither condition has wrong bindings among accepted positive-gold records.
Full grammar challenge positive recall is 11/18; EN 6/9, RU 5/9.
Both languages reject 13/13 negative challenge cases; substring accepts
8/13 in each language. Full grammar accepts all 12 development records.
Eight historical B2 records are semantically valid but outside grammar;
eight historical A records lack explicit release identity, so null gold
means missing required scope, not a judgment that their text is meaningless.
Historical strings and source digests are verified against exact originals.

Accepted known forms include tiny decimal differences and revision/metric
mismatches (the latter subsequently excluded by the existing predicate).
Missed valid records include paraphrases, changed word order and Russian
decimal comma. Substring acceptance of negation, hypothetical statements,
quoted records, corrections, multiple incompatible statements, conditional
or disallowed rules is not evidence that these are asserted measurements.

## End-to-end paired packets

13 synthetic packets, including scope mismatches, stale observation,
untrusted report, partial coverage and missing binding. Full grammar
matches 10/13 semantic reference states and reasons; three legitimate
packets are unbound, not falsely resolved. Substring matches 9/13: its
extra error promotes the negated observation to T. Full grammar preserves
U for the bound crossing-threshold controls in both languages and keeps
partial coverage unassessed. Historical B2 original packets remain unbound.
These counts include correct unassessed/no-eligible outcomes; they are not
13 independent numeric reasoning successes.

## Limitations and disposition

Authored paired records; challenge visible to implementer, no independent
annotation or representative traffic. Some texts are repeated (notably the
English decimal-comma control repeats the development point record);
historical B2 limit records also repeat. No blind holdout, population
precision estimate or general natural-language parser qualification.
The negative control demonstrates the risk of unanchored matching, not
that all other deterministic extractors fail. The exact predicate receives
manually supplied trusted metadata; text alone cannot establish scope,
authority, source independence or coverage. No runtime promotion.

Use deterministic binding only for explicitly known formats. The unresolved
operation is semantic binding of text not covered by the grammar, with exact
source spans and independently validated scope. A later model-based binder
would need new independently adjudicated examples, deterministic baseline,
false-acceptance and abstention controls, and a matched incremental benefit
test. Do not repair misses by indiscriminate substring matching or a
growing collection of fixture-specific rules. No further model calls made.

Replay: python -B research/evidence-workspace/quantitative_binding.py
reproduces result.json. The existing workspace suite exercises the
fixture, source spans, malformed records, scope, coverage, negative control
and archive replay.
