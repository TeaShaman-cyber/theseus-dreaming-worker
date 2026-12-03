# Exact scoped quantitative premises (#184)

Research-only follow-up to #97 and #166. The fixture and source pins were frozen
before implementation in 5142965ac44aec317d378a6fbad433889cfe7b2c.
No new model calls, dependencies, storage or production changes.

## Mechanism

Represent finite closed intervals and the predicate threshold in exact rational
milliseconds. For the six comparisons <, <=, >, >=, ==, !=, return T if every
possible value satisfies the predicate, F if none does, and U otherwise.
Strictness belongs to the comparison; open, infinite and missing interval
bounds are not supported. Invalid input is rejected, not vacuously true.
Only decimal strings of bounded length and explicit s/ms/us scales are accepted.

Scope is manually bound: subject, revision, metric, measurement identity,
independent receipt role and integer observation time within the inclusive
allowed window. Out-of-scope observations are excluded with reasons; eligible
intervals must be valid. This is eligibility over typed metadata, not
verification of source truth. PARTIAL/STALE coverage means unassessed (null).
COMPLETE with no eligible evidence means U, not F. Disjoint intervals for the
same measurement mean conflict, even if they agree on the predicate direction.
Do not intersect overlapping intervals to strengthen a result. Only unanimous
T or F from a consistent eligible set is categorical. No assumption of source
independence from labels alone.

## Results

| Measure | Observed |
|---|---:|
| Authored valid cases | 45/45 expected |
| Authored malformed cases | 16/16 rejected |
| T / F / U / unassessed | 14 / 8 / 20 / 3 |
| Exhaustive small rational grid | 1176/1176 |
| Unit invariance checks | 3528/3528 |
| New model calls | 0 |

The independent witness oracle checks both endpoints, the threshold when it
lies inside the interval, and midpoints between consecutive partition points.
For these six comparison operators the truth value cannot change except at
the threshold. The finite grid has 28 endpoint pairs, 7 thresholds and 6
operators. T/F/U counts 399/399/378. Conversion checks use all three units for
each predicate and independent Decimal-based representations in tests.
Scope/coverage/conflict cases have manually assigned gold, not an independent
human annotation. The grid exercises the predicate, not all source schemas.

On the 27 single-eligible-interval numeric controls, each naive lower, upper
and midpoint method produces 20 matching decisions and seven false decisive
decisions. They always choose a point and cannot preserve interval uncertainty.
This is a diagnostic of specific negative controls, not a comparison with
every possible deterministic implementation.

## Historical linkage

A threshold/N EN/RU/Azure observations each incorrectly marked [40,60] ms
sufficient for a strict <50ms proposition (C/S/C respectively). B2
latency-2-en and latency-2-ru incorrectly marked [40,60] ms FULL for the
non-strict <=50ms p95 question. The two bound cases both evaluate U. These are
five archived model outputs but only two distinct typed propositions; not five
independent tasks. Other A numeric positive/negative controls and B2 negative
answer are retained in the typed fixture. Original source and audit hashes are
verified; actual historical outputs are read back, not inferred from summaries.

Manual scope/quantity binding is an explicit oracle for this experiment, not
a demonstration that arbitrary Russian/English prose can be reliably parsed.
No overall model accuracy comparison: the models received natural language,
the operator receives typed inputs. No proof of reliable evidence extraction,
coverage, source authority, or production fitness.

## Disposition

Positive exact-operation result. A small standard-library predicate is
sufficient for the bound numeric operation. Do not introduce a general
symbolic solver, new database or model layer for this task. If pursued later,
evaluate the genuinely unresolved text-to-typed-premise binding separately
against frozen independent labels and exact evidence scope, with abstention
on ambiguous bindings. No runtime promotion.

Replay:
`python -B research/evidence-workspace/quantitative.py` reproduces result.json.
`python -B -m unittest discover -s research/evidence-workspace -p test_quantitative.py`
checks fixture identity, independent witness oracle, unit invariance, malformed
inputs, scope and exact archive replay.
