# Bounded text alternative extraction (#190)

Prospective author-labeled calibration, frozen at
943fb9f28ba9f62bd433bb3cf600693ca8e7bc93 before implementation.
20 text rows, 23 distinct labeled typed branches (duplicate occurrences
within a row count once for branch scoring). Not independent gold or a
general-language benchmark.

Reuse existing clause binder and alternative resolver. Split only explicit
comma-or clause boundaries before a fully matched common property tail.
Every complete clause is checked, and unknown clauses retain an unresolved
branch. Literal source offsets preserve each occurrence. All proposals use
PROPOSED / UNKNOWN roster, regardless of grammatical coverage; no common
key or execution authority is granted.

| Method | Matched branches | Missing | Extra |
|---|---:|---:|---:|
| First-clause binder with same property-tail parser | 10 | 13 | 0 |
| Explicit alternative extraction | 17 | 6 | 0 |

Nine full grammar matches, two partial matches, eleven rows with at least
one unresolved branch. Six missing branches in five rows: t09 suffix role
constraint; t10 coordinated role phrase (two branches); t11 abbreviated
second clause; t16 subject inside the property request; t18 negated role
contrast. No rule tuning after observing the frozen cohort. Unsupported
reviewer role in t08 remains unresolved while the explicit artifact branch
survives. t20 preserves both repeated literal occurrences, but unique
branch scoring counts one. Zero promoted selections, zero model calls.

This measures recovery of explicitly authored constraint descriptors, not
correct answers or model accuracy. A complete grammatical match does not
establish complete semantic interpretation. The next comparison should
use the measured missing-branch cases to define an independent new cohort
and evaluate bounded model-proposed alternatives, including unsupported
roles and missing roster coverage, without promoting model self-reports.

Replay with Node 22: `node research/runs/20261204-native-text-alternatives/propose.mjs`
emits the two existing verification messages then JSON identical to
report.json. Six focused tests, 612/612 full JS tests PASS. No dependency
added. Research witness only; no runtime or authority change.
