# Incremental conditional certificate refresh (#97)

Research only. 128 authored policies in 32 disjoint dependency groups,
16 snapshots including additions, removals, binding changes, exact
source hash changes, coverage loss/restoration and policy changes.
Already-bound states and digests are synthetic inputs, not evidence
authentication or semantic extraction.

The exact diff compares all supplied premises and policy identities
against the previous snapshot. Reverse dependency selection uses old and
new maps, and a change to the scope-wide coverage marks every policy
affected. Partial/stale coverage or missing binding yields no verdict.
This is intentionally conservative: missing is not an assessed U.
Each result preserves complete bound inputs, policy identity and all
inclusion-minimal certificates. No source or alternative deleted.
The full independent oracle uses a three-valued lattice and exhaustive
completion enumeration. All results, not just decisions, match after
every transition. Tests include 48 seeded mutation steps and explicit
invalid-input/aliasing controls.

| Work measure | Full | Incremental |
|---|---:|---:|
| Policy evaluations (includes unassessed results) | 2047 | 662 |
| Result mismatches | 0 | 0 |

Full snapshot diff performs 2061 premise and 2048 policy comparisons.
Four results change solely due to new provenance with the same states
and verdict. No-change/unrelated addition: zero policy evaluations.
One changed premise affects four of 128 policies. Global coverage
change or all groups changed: all 128. No claim that these authored
fanouts represent actual history.

DuckDB per-transition join is an alternative dependency-selection
route, not an obligatory service. The thin default scans dependency
bindings in memory; both routes have exact parity. Work counts alone
do not establish a speedup: full diff, validation, copying and
dependency selection are additional overhead. See separate timing
observation for exploratory elapsed time; it is not replayed as a
deterministic result.

Reproduce with pinned research environment:
python -B research/evidence-workspace/incremental_probe.py
and compare with result.json. The workspace suite includes frozen
result and independent oracle tests. No external API or production
persistence used.

## Exploratory wall time

Six repetitions per arm, rotating the order, same evaluator and snapshots,
exact full result parity outside the timed interval. Source commit
2ff26f2c330b8d3655b3e39c6e5ab0d0856531b3; Python 3.12.3, DuckDB 1.4.3,
shared exe.dev x86_64 VM. Median: full 116.393 ms, memory incremental
87.583 ms, SQL incremental 1383.839 ms. Full and memory timing ranges
overlap; this is a small exploratory measurement with host noise, not
a statistically established speedup or a representative production
benchmark. SQL arm recreates the in-memory connection and dependency
tables per nonempty premise delta; it does not benchmark persistent
DuckDB indexes or batched SQL. The simpler memory scan is sufficient
for this scale. Raw samples and execution order are in timing.json.
