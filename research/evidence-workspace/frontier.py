"""Research-only bounded closure over an explicitly scoped synthetic multigraph."""
import duckdb

MAX_NODES = 256
MAX_EDGES = 1024
MAX_DEPTH = 32
MAX_FIELD = 256

RECURSIVE = """
WITH RECURSIVE reach(id,depth) AS (
    SELECT CAST(? AS VARCHAR), 0
    UNION
    SELECT e.dst, r.depth+1 FROM reach r JOIN eligible e ON r.id=e.src
    WHERE r.depth < ?
)
SELECT id, min(depth) AS depth FROM reach GROUP BY id
"""
KEYED = """
WITH RECURSIVE reach(id,depth) USING KEY(id) AS (
    SELECT CAST(? AS VARCHAR), 0
    UNION
    SELECT e.dst, min(r.depth+1)
    FROM reach r JOIN eligible e ON r.id=e.src
    WHERE r.depth < ? AND NOT EXISTS (
        SELECT 1 FROM recurring.reach old
        WHERE old.id=e.dst AND old.depth<=r.depth+1
    )
    GROUP BY e.dst
)
SELECT id,depth FROM reach
"""
METHODS = {"recursive": RECURSIVE, "keyed": KEYED}


def field_ok(value):
    return type(value) is str and 0 < len(value) <= MAX_FIELD


class Graph:
    def __init__(self, nodes, edges, scope):
        if not field_ok(scope) or not 1 <= len(nodes) <= MAX_NODES or len(edges) > MAX_EDGES:
            raise ValueError("graph bounds")
        if not all(field_ok(n) for n in nodes) or len(set(nodes)) != len(nodes):
            raise ValueError("node identity")
        self.nodes = frozenset(nodes)
        if any(len(e) != 6 or not all(field_ok(v) for v in e) or
               e[2] not in self.nodes or e[3] not in self.nodes for e in edges):
            raise ValueError("edge shape or endpoint")
        if len({e[0] for e in edges}) != len(edges):
            raise ValueError("edge identity")
        if duckdb.__version__ != "1.4.3":
            raise ValueError("engine identity")
        self._db = duckdb.connect(":memory:", config={"enable_external_access":"false", "threads":1})
        try:
            self._db.execute("""CREATE TABLE edges(id VARCHAR PRIMARY KEY, scope VARCHAR,
                src VARCHAR,dst VARCHAR,kind VARCHAR,ref VARCHAR)""")
            if edges:
                self._db.executemany("INSERT INTO edges VALUES (?,?,?,?,?,?)", edges)
            self._db.execute("""CREATE TABLE eligible AS SELECT * FROM edges
                WHERE scope=? AND kind IN ('requires','supports','contradicts')""", [scope])
        except Exception:
            self.close()
            raise

    def close(self):
        self._db.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def closure(self, seed, depth, method="recursive"):
        if not field_ok(seed) or seed not in self.nodes or type(depth) is not int or not 0 <= depth <= MAX_DEPTH:
            raise ValueError("query bounds")
        if method not in METHODS:
            raise ValueError("unknown method")
        self._db.execute("CREATE OR REPLACE TEMP TABLE reached AS " + METHODS[method], [seed, depth])
        nodes = self._db.execute("SELECT id,depth FROM reached ORDER BY id").fetchall()
        edges = self._db.execute("""SELECT e.* FROM eligible e
            JOIN reached s ON e.src=s.id JOIN reached d ON e.dst=d.id
            ORDER BY e.id""").fetchall()
        frontier = self._db.execute("""SELECT e.* FROM eligible e
            JOIN reached s ON e.src=s.id LEFT JOIN reached d ON e.dst=d.id
            WHERE d.id IS NULL ORDER BY e.id""").fetchall()
        return {"nodes":nodes, "edges":edges, "frontier":frontier, "complete":not frontier}
