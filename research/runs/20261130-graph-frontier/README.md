# Bounded graph closure and path multiplicity (#160)

Research-only deterministic experiment, DuckDB 1.4.3 / Python 3.12,
same hash-pinned binary wheel as #159. No extension, model inference,
real history or persistent graph storage.

## Coverage and provenance

The graph has bounded nodes, unique edge IDs, snapshot scope and relation
types. Native recursive CTE and keyed recursion return minimum distances,
all eligible internal edges (including parallel contradictory edges), and
outgoing edges from reached to unreached nodes. Complete means the frontier
is empty relative to the supplied scoped graph, not that the source corpus
is complete or that any claim is true.

Independent BFS/edge-partition oracle: five focused tests, including
12 seeded multigraphs x 4 depth limits x 2 SQL strategies = 96 comparisons,
plus explicit cycle/parallel edge, diamond/shortcut, isolated root,
wrong-scope, excluded relation and invalid input controls.
Both SQL strategies preserve exact node, edge and frontier sets.

## Layered diamond measurement

Each layer contains two alternative two-edge routes to a common next
vertex; n layers give 3n+1 vertices, 4n edges and 2^n ordered paths.
SQL UNION ALL counted paths; for 4, 8 and 12 layers, actual ordered
edge-ID sequences were also materialized and compared exactly against
independent itertools.product enumeration. At 16 layers, count only;
the materialization bound rejects larger than 12.

| Layers | Vertices | Edges | Paths | Closure JSON bytes | All-path packet JSON bytes |
|---:|---:|---:|---:|---:|---:|
| 4 | 13 | 16 | 16 | 1029 | 2117 |
| 8 | 25 | 32 | 256 | 2007 | 41141 |
| 12 | 37 | 48 | 4096 | 2987 | 944645 |
| 16 | 49 | 64 | 65536 | 3967 | not materialized |

Both representations share the same full edge dictionary; the path
packet adds all ordered edge-ID lists, whereas closure adds minimum
distances and frontier. These are measured UTF-8 bytes, not model tokens
or performance benchmarks. The exact same graph can reconstruct its
paths, but closure is not a replacement for an arbitrary ordered proof
trace or Boolean AND/OR rule evaluation. Synthetic layered DAGs are an
adverse scaling control, not a representative history distribution.

Reproduce with the pinned research environment:
python -B research/evidence-workspace/frontier_probe.py
and compare to result.json. The existing workspace suite includes
the new tests and exact frozen result replay.
