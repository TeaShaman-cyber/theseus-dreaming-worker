"""Optional signed DuckPGQ smoke on the frozen #97 synthetic policy gold.

Run from an isolated directory containing the exact pinned extension binary.
Never run with user/model-supplied SQL. No automatic download or installation.
"""
import hashlib
import itertools
import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1] / "decision-slicing"
PINS = {
    "new-cases-gold.json": "d1e593fcebe9c43576f6887727e98559beb82296c61c99245ee4d002bfee84f7",
    "paired-gold.json": "d78c440d9e512c76a9ede701939f72007475cdadf20bd2fad00f6ac4100bbc09",
    "reuse-gold.json": "6f8bc2c1d7dab4cbc89a6915dbb642de2bda5427859ee8e2cfcde1857f694c54",
}
EXTENSION_SHA = "b970f39ee256a0aa5001e86645efecd1874a3047a2fe2730d639dbc1f4f8fe75"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load_snapshots():
    gold = {}
    for name, digest in PINS.items():
        data = (ROOT / name).read_bytes()
        if sha(data) != digest:
            raise ValueError("fixture identity")
        gold[name] = json.loads(data)
    policies = gold["new-cases-gold.json"] | gold["paired-gold.json"]
    return policies | {k + "-changed": {**v, "supportSets": policies[k]["supportSets"]}
                       for k, v in gold["reuse-gold.json"].items()}


def verdict(states, support_sets):
    paths = ["F" if any(states[a] == "F" for a in group) else
             "T" if all(states[a] == "T" for a in group) else "U"
             for group in support_sets]
    return "ALLOW" if "T" in paths else "DENIED" if all(p == "F" for p in paths) else "DEFER"


def populate(db, snapshots):
    nodes, edges = set(), set()
    members, valuations, expected = [], [], []
    for case, snap in snapshots.items():
        def node(kind, ident):
            n = case + "/" + kind + "/" + ident
            nodes.add((n, case, kind))
            return n

        decision = node("decision", "root")
        for i, group in enumerate(snap["supportSets"]):
            gate = node("set", str(i))
            edges.add((decision, gate, "alternative"))
            for atom in group:
                edges.add((gate, node("atom", atom), "requires"))
                members.append((case, i, atom))
        for premise in snap["premises"]:
            for ref in premise["refs"]:
                edges.add((node("atom", premise["id"]), node("ref", ref), "cites"))
        atoms = sorted({a for group in snap["supportSets"] for a in group})
        for i, values in enumerate(itertools.product("TFU", repeat=len(atoms))):
            states = dict(zip(atoms, values, strict=True))
            valuations.extend((case, i, a, v) for a, v in states.items())
            expected.append((case, i, verdict(states, snap["supportSets"]), verdict(states, [atoms])))
    db.executemany("INSERT INTO nodes VALUES (?,?,?)", sorted(nodes))
    db.executemany("INSERT INTO edges VALUES (?,?,?)", sorted(edges))
    db.executemany("INSERT INTO membership VALUES (?,?,?)", members)
    db.executemany("INSERT INTO valuation VALUES (?,?,?,?)", valuations)
    db.executemany("INSERT INTO expected VALUES (?,?,?,?)", expected)


def probe():
    extension = Path.cwd() / "duckpgq.duckdb_extension"
    if duckdb.__version__ != "1.4.3" or sha(extension.read_bytes()) != EXTENSION_SHA:
        raise ValueError("pinned engine/extension identity")
    snapshots = load_snapshots()
    with duckdb.connect(config={"threads": 1, "allow_unsigned_extensions": "false",
                                "autoinstall_known_extensions": "false",
                                "autoload_known_extensions": "false"}) as db:
        db.load_extension(str(extension))
        db.execute("SET enable_external_access=false")
        db.execute("""CREATE TABLE nodes(id VARCHAR PRIMARY KEY, snapshot VARCHAR, kind VARCHAR);
          CREATE TABLE edges(src VARCHAR,dst VARCHAR,kind VARCHAR);
          CREATE TABLE membership(policy VARCHAR,set_id INTEGER,atom VARCHAR);
          CREATE TABLE valuation(policy VARCHAR,valuation_id INTEGER,atom VARCHAR,state VARCHAR);
          CREATE TABLE expected(policy VARCHAR,valuation_id INTEGER,decision VARCHAR,flat_decision VARCHAR)""")
        populate(db, snapshots)
        db.execute("""CREATE PROPERTY GRAPH evidence VERTEX TABLES (nodes)
          EDGE TABLES (edges SOURCE KEY (src) REFERENCES nodes(id)
          DESTINATION KEY (dst) REFERENCES nodes(id) LABEL link)""")
        graph = db.execute("""FROM GRAPH_TABLE(evidence
          MATCH p = ANY SHORTEST (a:nodes)-[e:link]->{1,3}(b:nodes)
          WHERE a.kind='decision' AND b.kind='ref'
          COLUMNS(a.snapshot AS snapshot,b.id AS ref)) ORDER BY snapshot,ref""").fetchall()
        recursive = db.execute("""WITH RECURSIVE reach(snapshot,id) AS (
          SELECT snapshot,id FROM nodes WHERE kind='decision' UNION
          SELECT r.snapshot,e.dst FROM reach r JOIN edges e ON r.id=e.src)
          SELECT r.snapshot,r.id FROM reach r JOIN nodes n ON r.id=n.id
          WHERE n.kind='ref' ORDER BY r.snapshot,r.id""").fetchall()
        refs = sorted((case, case+"/ref/"+ref) for case, snap in snapshots.items()
                      for ref in {r for p in snap["premises"] for r in p["refs"]})
        if graph != refs or recursive != refs or len(refs) != 23:
            raise ValueError("graph/oracle mismatch")
        counts = db.execute("""WITH terms AS (
          SELECT m.policy,v.valuation_id,m.set_id,
          CASE WHEN bool_or(v.state='F') THEN 'F'
               WHEN bool_and(v.state='T') THEN 'T' ELSE 'U' END AS term
          FROM membership m JOIN valuation v USING(policy,atom)
          GROUP BY m.policy,v.valuation_id,m.set_id
        ), decisions AS (
          SELECT policy,valuation_id,
          CASE WHEN bool_or(term='T') THEN 'ALLOW'
               WHEN bool_and(term='F') THEN 'DENIED' ELSE 'DEFER' END AS decision
          FROM terms GROUP BY policy,valuation_id
        )
        SELECT count(*), count(*) FILTER(WHERE d.decision!=e.decision),
               count(*) FILTER(WHERE e.flat_decision!=e.decision)
        FROM decisions d JOIN expected e USING(policy,valuation_id)""").fetchone()
        if counts != (432, 0, 200):
            raise ValueError("three-valued oracle mismatch")
        db.execute("""CREATE TABLE checks(revision VARCHAR, at_time INTEGER, status VARCHAR);
          INSERT INTO checks VALUES ('r7',10,'passed'),('r7',20,'passed'),
            ('r7',20,'failed'),('r8',21,'passed');
          CREATE TABLE requests(revision VARCHAR,at_time INTEGER);
          INSERT INTO requests VALUES ('r7',22),('r6',22)""")
        asof = db.execute("""SELECT q.revision,q.at_time,c.at_time,c.status
          FROM requests q ASOF LEFT JOIN checks c
          ON q.revision=c.revision AND q.at_time>=c.at_time ORDER BY q.revision""").fetchall()
        conflicts = db.execute("""SELECT revision,at_time,list(DISTINCT status ORDER BY status)
          FROM checks GROUP BY revision,at_time HAVING count(DISTINCT status)>1""").fetchall()
        if asof[0] != ("r6",22,None,None) or asof[1][:3] != ("r7",22,20):
            raise ValueError("asof scope mismatch")
        if conflicts != [("r7",20,["failed","passed"])]:
            raise ValueError("conflict lost")
        packed = db.execute("""SELECT to_json(list(struct_pack(revision:=revision,
          at_time:=at_time, state:=status) ORDER BY revision,at_time,status)) FROM checks""").fetchone()[0]
        if len(json.loads(packed)) != 4:
            raise ValueError("projection lost a row")
        return {"snapshots": len(snapshots), "references": len(refs),
                "valuations": counts[0], "sql_mismatch": counts[1], "flatten_mismatch": counts[2],
                "asof": asof, "conflicts": conflicts, "packed": json.loads(packed)}


if __name__ == "__main__":
    print(json.dumps(probe(), indent=2, sort_keys=True))
