# DuckDB capability notes — 2026-11-30 (#158)

## Observed on the pinned Python 3.12 / DuckDB 1.4.3 Linux amd64 runtime

DuckPGQ is a community extension implementing SQL/PGQ (SQL:2023).
Official references:
- https://duckdb.org/community_extensions/extensions/duckpgq
- https://duckdb.org/docs/1.4/sql/query_syntax/with
- https://duckdb.org/2025/05/23/using-key

The extension endpoint for v1.4.3/linux_amd64 returned HTTP 200.
Standard HTTPS INSTALL with automatic extension loading disabled required httpfs.
Instead, fetched the exact versioned gzip from the community endpoint into
a temporary directory, decompressed, and loaded explicitly with
allow_unsigned_extensions=false. Observed extension version ffeee44;
uncompressed binary SHA-256:
b970f39ee256a0aa5001e86645efecd1874a3047a2fe2730d639dbc1f4f8fe75.
No shared installation, no unsigned extensions, no version upgrade.
After loading, SET enable_external_access=false succeeded and was read back.
The extension is not a trusted source of evidence merely because it loads.

Reproducible small synthetic SQL probe (load the pinned binary before disabling
external access; never let a model specify an extension path or SQL):

```sql
CREATE TABLE nodes(id VARCHAR PRIMARY KEY);
INSERT INTO nodes VALUES ('decision'),('claim'),('support'),('counter'),('other');
CREATE TABLE links(src VARCHAR,dst VARCHAR,kind VARCHAR);
INSERT INTO links VALUES ('decision','claim','requires'),
 ('claim','support','supports'),('claim','counter','contradicts'),
 ('claim','decision','requires'),('claim','other','unrelated');
CREATE TABLE relevant AS SELECT * FROM links
 WHERE kind IN ('requires','supports','contradicts');

CREATE PROPERTY GRAPH evidence VERTEX TABLES (nodes)
 EDGE TABLES (relevant SOURCE KEY (src) REFERENCES nodes(id)
 DESTINATION KEY (dst) REFERENCES nodes(id) LABEL link);

FROM GRAPH_TABLE (evidence
 MATCH p = ANY SHORTEST (a:nodes)-[e:link]->{1,3}(b:nodes)
 WHERE a.id='decision'
 COLUMNS (b.id AS target,path_length(p) AS depth))
 ORDER BY target;

WITH RECURSIVE reach(id) AS (
 SELECT 'decision' UNION
 SELECT l.dst FROM reach r JOIN relevant l ON r.id=l.src
) SELECT id FROM reach ORDER BY id;

WITH RECURSIVE r(id,depth) USING KEY(id) AS (
 SELECT 'decision',0 UNION
 SELECT l.dst,min(r.depth+1) FROM r JOIN relevant l ON r.id=l.src
 WHERE NOT EXISTS (SELECT 1 FROM recurring.r AS old
                   WHERE old.id=l.dst AND old.depth<=r.depth+1)
 GROUP BY l.dst
) SELECT * FROM r ORDER BY id;
```

Observed results: PGQ claim=1, counter=2, support=2;
ordinary CTE claim/counter/decision/support; USING KEY claim=1,
counter=2, decision=0, support=2. Same reachable set when including
the seed. The unrelated edge was excluded before graph construction.
The cycle terminated. This is a smoke test, not a performance benchmark
or a proof of extension correctness on arbitrary graphs.

## Practical design for Dreaming Worker

Use relational edge tables as the inspectable substrate, with exact
source references, relation type, scope and snapshot coverage. A graph
projection is derived; it never creates authority or converts inferred
relations to facts. Traverse backward from an explicit question/decision;
include supports AND counterevidence, not only the shortest path or the
highest PageRank node. Graph reachability is not logical entailment:
AND/OR obligations, contradictions and unknown still need an evaluator.
Check scope and freshness BEFORE traversal; depth limits and partial
coverage must stay visible. A model may propose candidate relations,
but must not execute arbitrary SQL or certify their truth.

Default to native recursive CTE/USING KEY when sufficient, since no
additional binary dependency is needed. Compare PGQ on the same
reachable sets, cycle, diamond, duplicate edge and cutoff fixtures
before adoption. No graph database or extension in production.

## Other documented capabilities, not yet exercised in this probe

- ASOF JOIN: temporal correspondence, e.g. preceding observation for a
  run. One matched row is not complete history; do not hide conflicts.
  https://duckdb.org/docs/stable/sql/query_syntax/from
- LIST/STRUCT/MAP, JSON transformations: retain structured source IDs,
  compact nested evidence, avoid flattening semantic distinctions.
  https://duckdb.org/docs/1.4/sql/data_types/overview
  https://duckdb.org/docs/1.4/data/json/json_functions
- Parquet projection and filter pushdown: portable bounded snapshots
  and selective reads without a new persistent service.
  https://duckdb.org/docs/extensions/parquet
- FTS BM25: lexical retrieval candidates; verify actual index freshness,
  scope and coverage separately.
  https://duckdb.org/docs/current/core_extensions/full_text_search
- VSS/HNSW: optional approximate semantic candidate retrieval, not
  exhaustive counterevidence or truth. Experimental index persistence
  and memory-accounting limitations; no dependency added.
  https://duckdb.org/docs/lts/core_extensions/vss

Prioritize graph/temporal queries and structured projections, then
benchmark FTS/VSS only for unresolved retrieval tasks. No production
change; only the graph smoke and existing evidence workspace were run.

## Replay of existing decision-slicing fixtures

Optional probe graph_policy_probe.py, tested with the same signed pinned
extension and engine. Run from an isolated scratch directory containing the
exact pinned duckpgq.duckdb_extension, using the pinned Python environment
and the absolute repository script path. It checks all three source fixture
hashes and extension bytes before execution; no install or inference.

Existing #97 manual gold: Maple, Linden, Ash, Birch and the changed Ash/Birch
snapshots. Graph nodes are namespaced by snapshot; decision -> alternative
support set -> required atom -> exact cited reference. PGQ and ordinary
recursive CTE recover the same 23/23 reference identities over six snapshots.
No claim of automatic semantic edge extraction.

SQL grouping by alternative support-set ID, with three-valued AND within a
set and OR across sets, agrees with an independent Python formula on all
432 assignments across the six snapshots (270 unique policy assignments;
two policies repeated). Flattening the alternatives into one conjunction
misclassifies 200/432 (114/270 distinct policy assignments). This is an
exhaustive check of authored rules, not model accuracy or independent
validation of real policy translation.

Temporal control: ASOF LEFT JOIN scoped by revision gives NULL for absent r6
and one r7 row at time 20 for a request at 22. Two conflicting statuses exist
at that same timestamp. ASOF returned passed in this run; the choice must
not be treated as tie resolution or absence of counterevidence. Separate
GROUP BY / list(DISTINCT status) retains both failed and passed. Native
LIST/STRUCT/to_json projection preserves all four synthetic check rows.
Thus ASOF and nested types are now smoke-tested, not just documented.

## Bounded closure rather than enumerating every path (#160)

Native recursive CTE and USING KEY, no extension required. Return minimum
vertex distances, all eligible internal edges with exact identities, and
outgoing frontier edges. A depth-limited result with nonempty frontier is
incomplete; empty frontier proves only closure within the supplied snapshot
and fixed scoped relation vocabulary. A cycle, parallel contradictory edges,
a diamond with a shortcut, and 96 seeded multigraph comparisons agree with
an independent BFS. Preserve AND/OR support sets separately.

On layered diamond DAGs, 12 layers gave 4096 ordered paths (all checked
against independent enumeration) over 37 vertices and 48 edges. Serialized
closure 2987 bytes versus 944645 for the identical edge dictionary plus
all ordered paths. At 16 layers, SQL counted 65536 paths; closure 3967 bytes,
path packet deliberately not materialized. These are structural and byte
measurements, not token savings, runtime benchmark or general proof
compression. Preserve path identity when specifically required; derive
paths on demand rather than including every possible walk by default.
See research/runs/20261130-graph-frontier.

## Conditional decision certificates (#97)

A complete scoped graph retains all evidence; a certificate answers the
narrower question of which known premise states suffice for one fixed
decision over all admissible T/F/U completions. Never remove the other
evidence or confuse a certificate with an authority decision.
DuckDB completion groups and independent analytical DNF certificates
agree over 270 full valuations (361 minimal sets); independent Python
checks 832 partial valuations. Among these, 80 have multiple minimal
sets, and 21 have differently sized minimal sets. Keep inclusion-minimal
alternatives, not just one minimum cardinality set. Six frozen snapshots
need 11 versus 23 bound premise references for current decisions; rule
text, provenance overhead and tokens are not counted. Birch keeps ALLOW
after its prior certificate ceases to be valid: a different support path
becomes sufficient. Exact rule, per-atom binding and source identity must
be checked before reuse. No production change or scalable complexity claim.
See research/runs/20261130-minimal-certificates.

## Incremental refresh (#97)

Exact snapshot diff and reverse dependency selection preserve complete
conditional certificate results, including same-state source changes.
In a 128-policy synthetic control, 662 versus 2047 evaluations over
16 snapshots, with zero disagreements against independent full rebuild.
Scope-wide coverage loss invalidates all results; missing is not U.
The thin in-memory scan is compared against a DuckDB join; fewer
evaluations do not imply lower wall time. Full snapshot comparison and
dependency processing overhead remain. No production cache, change
feed or authority claim. See research/runs/20261130-incremental-certificates.

## Transitive candidate refresh (#97)

A graph of dependent candidate interpretations needs exact parent artifact
identity, not merely equal conclusion values. A 96-node / 16-snapshot
synthetic control had 400 vs 1339 full computations and exact independent
recursive-oracle parity. Value-only reuse had 396 computations but four
obsolete provenance records despite zero value mismatches. Missing inputs
and cycles remain unassessed, and old cache cannot seed circular support.
Global roster/coverage loss blocks all; independent branches can survive
local dependency failure. Plain Python topological evaluation suffices
for this bounded graph. No graph extraction, model accuracy, production
cache or token claim. See research/runs/20261201-dependent-hypotheses.
