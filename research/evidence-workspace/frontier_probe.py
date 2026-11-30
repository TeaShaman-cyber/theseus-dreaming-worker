"""Reproducible bounded path-multiplicity measurement, no model inference."""
import itertools
import json
import duckdb

from frontier import Graph, MAX_DEPTH


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def diamond(layers):
    if type(layers) is not int or not 1 <= layers <= MAX_DEPTH // 2:
        raise ValueError("layer bound")
    nodes = ["j00"]
    edges = []
    for i in range(layers):
        origin, target = f"j{i:02}", f"j{i+1:02}"
        nodes.append(target)
        for side in ("a", "b"):
            middle = f"{side}{i:02}"
            nodes.append(middle)
            for suffix, src, dst in (("in", origin, middle), ("out", middle, target)):
                ident = f"{i:02}{side}-{suffix}"
                edges.append((ident, "r7", src, dst, "requires", "ref:" + ident))
    return nodes, edges


def measure(layers, *, materialize):
    nodes, edges = diamond(layers)
    if type(materialize) is not bool or (materialize and layers > 12):
        raise ValueError("materialization bound")
    with Graph(nodes, edges, "r7") as graph:
        closure = graph.closure("j00", 2*layers)
        if not closure["complete"] or graph.closure("j00", 2*layers, "keyed") != closure:
            raise ValueError("closure parity")
    if len(closure["nodes"]) != 3*layers+1 or len(closure["edges"]) != 4*layers:
        raise ValueError("closure identity")
    with duckdb.connect(":memory:", config={"enable_external_access":"false", "threads":1}) as db:
        db.execute("CREATE TABLE edges(id VARCHAR,src VARCHAR,dst VARCHAR)")
        db.executemany("INSERT INTO edges VALUES (?,?,?)", [(e[0], e[2], e[3]) for e in edges])
        count = db.execute("""WITH RECURSIVE paths(id,depth) AS (
            SELECT 'j00',0 UNION ALL
            SELECT e.dst,p.depth+1 FROM paths p JOIN edges e ON p.id=e.src
            WHERE p.depth < ?
        ) SELECT count(*) FROM paths WHERE id=?""", [2*layers,f"j{layers:02}"]).fetchone()[0]
        if count != 2**layers:
            raise ValueError("path multiplicity")
        path_bytes, exact = None, None
        if materialize:
            actual = [r[0] for r in db.execute("""WITH RECURSIVE paths(id,depth,steps) AS (
                SELECT 'j00',0,[]::VARCHAR[] UNION ALL
                SELECT e.dst,p.depth+1,list_append(p.steps,e.id)
                FROM paths p JOIN edges e ON p.id=e.src WHERE p.depth < ?
            ) SELECT steps FROM paths WHERE id=? ORDER BY steps""",
                [2*layers,f"j{layers:02}"]).fetchall()]
            expected = sorted([[f"{i:02}{side}-{suffix}" for i,side in enumerate(sides)
                                for suffix in ("in","out")]
                               for sides in itertools.product("ab",repeat=layers)])
            exact = actual == expected
            if not exact:
                raise ValueError("path identity")
            # Identical edge dictionary in both representations. Enumeration adds
            # every ordered path; closure adds vertex distances and frontier.
            path_bytes = len(encode({"edges":closure["edges"],"paths":actual}))
    return {"layers":layers,"nodes":len(nodes),"edges":len(edges),"paths":count,
            "closure_bytes":len(encode(closure)),"path_packet_bytes":path_bytes,
            "exact_path_parity":exact}


def report():
    return {"duckdb":duckdb.__version__,"kind":"DETERMINISTIC_GRAPH_CONTROL",
            "results":[measure(n,materialize=n<=12) for n in (4,8,12,16)]}


if __name__=="__main__":
    print(json.dumps(report(),indent=2,sort_keys=True))
