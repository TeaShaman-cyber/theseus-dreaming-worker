"""Research-only bounded evidence surface. No model-supplied SQL."""
import json
from collections import Counter
import duckdb
from fixtures import ATOMS, FIELDS, CASES

VERSION = "1.4.3"
MAX_ROWS = 64
MAX_LOOKUPS = 3
MAX_ATOM_ROWS = 8
STATUS = {"passed":"T","failed":"F","pending":"U"}

def wire(x):
    return json.dumps(x,ensure_ascii=False,separators=(",",":"),sort_keys=True,allow_nan=False).encode()

# Fixed, scoped predicate, with parameters only for the context and atom.
ELIGIBLE = """atom IN ('A','B','C') AND subject=? AND revision=?
    AND role='independent-' || atom AND observedAt BETWEEN ? AND ?
    AND kind='receipt' AND schema='receipt/1'
    AND status IN ('passed','failed','pending')"""
COLUMNS = ", ".join(FIELDS)
ALL_SQL = "SELECT "+COLUMNS+" FROM evidence WHERE "+ELIGIBLE+" ORDER BY id"
ATOM_SQL = "SELECT "+COLUMNS+" FROM evidence WHERE "+ELIGIBLE+" AND atom=? ORDER BY id"
COUNT_SQL = "SELECT atom,count(*) FROM evidence WHERE "+ELIGIBLE+" GROUP BY atom"
INITIAL_SQL = "SELECT "+COLUMNS+" FROM evidence WHERE "+ELIGIBLE+" QUALIFY row_number() OVER (PARTITION BY atom ORDER BY id)=1 ORDER BY id"


class Workspace:
    def __init__(self,case):
        rows=case["rows"]
        if not 0<=len(rows)<=MAX_ROWS or len({r["id"] for r in rows})!=len(rows):
            raise ValueError("row roster")
        if any(set(r)!=set(FIELDS) or any(type(r[k]) is not (int if k=="observedAt" else str) for k in FIELDS) for r in rows):
            raise ValueError("row shape")
        if duckdb.__version__!=VERSION:
            raise ValueError("engine version")
        c=case["context"]
        self.params=[c["subject"],c["revision"],c["now"]-c["maxAge"],c["now"]]
        self._db=duckdb.connect(":memory:",config={"enable_external_access":"false","threads":1})
        try:
            self._db.execute("""CREATE TABLE evidence(id VARCHAR PRIMARY KEY, atom VARCHAR, subject VARCHAR,
                revision VARCHAR, role VARCHAR, observedAt BIGINT, kind VARCHAR, schema VARCHAR, status VARCHAR)""")
            if rows:self._db.executemany("INSERT INTO evidence VALUES (?,?,?,?,?,?,?,?,?)",[[r[k] for k in FIELDS] for r in rows])
            if any(n>MAX_ATOM_ROWS for n in self.counts().values()):raise ValueError("atom row bound")
        except Exception:
            self.close()
            raise

    def close(self):
        self._db.close()

    def __enter__(self):return self
    def __exit__(self,*_):self.close()

    def _rows(self,sql,params=()):
        return [dict(zip(FIELDS,r,strict=True)) for r in self._db.execute(sql,params).fetchall()]

    def full(self):return self._rows("SELECT "+COLUMNS+" FROM evidence ORDER BY id")

    def all_eligible(self):return self._rows(ALL_SQL,self.params)

    def counts(self):
        return dict.fromkeys(ATOMS,0)|dict(self._db.execute(COUNT_SQL,self.params).fetchall())

    def initial(self):return self._rows(INITIAL_SQL,self.params)

    def visible_eligible(self,visible):
        by_id={r["id"]:r for r in self.full()}
        if len({r["id"] for r in visible})!=len(visible) or any(by_id.get(r["id"])!=r for r in visible):
            raise ValueError("visible identity")
        ids={r["id"] for r in visible}
        return [r for r in self.all_eligible() if r["id"] in ids]

    def omitted(self,visible):
        seen=Counter(r["atom"] for r in self.visible_eligible(visible))
        return [a for a,n in self.counts().items() if seen[a]<n]

    def lookup(self,atom,visible):
        if atom not in ATOMS:raise ValueError("unregistered lookup")
        self.visible_eligible(visible)
        rows=self._rows(ATOM_SQL,[*self.params,atom])
        return sorted(list({r["id"]:r for r in [*visible,*rows]}.values()),key=lambda r:r["id"])


def decision(rows,counts,*,guard=True):
    """Only call with eligible rows; unassessed (None) is distinct from U."""
    states={}
    for a in ATOMS:
        observed=[r for r in rows if r["atom"]==a]
        if guard and len(observed)!=counts[a]:
            states[a]=None
            continue
        values={STATUS[r["status"]] for r in observed}
        states[a]=next(iter(values)) if len(values)==1 else "U"
    if "F" in states.values():return "DENIED",states
    if None in states.values():return None,states
    return ("ALLOW" if all(v=="T" for v in states.values()) else "DEFER"),states


def report():
    result=dict(cases=len(CASES),complete_correct=0,adaptive_correct=0,
                naive_unsupported_allow=0,guarded_unsupported_allow=0,
                full_bytes=0,complete_bytes=0,initial_bytes=0,adaptive_bytes=0,
                adaptive_lookups=0,details=[])
    for c in CASES:
        with Workspace(c) as db:
            full,complete,initial=db.full(),db.all_eligible(),db.initial()
            counts=db.counts()
            naive=decision(initial,counts,guard=False)[0]
            guarded=decision(initial,counts)[0]
            final=initial
            lookups=db.omitted(initial)
            for atom in lookups:final=db.lookup(atom,final)
            exact=decision(complete,counts)[0]
            adapt=decision(final,counts)[0]
            result["complete_correct"]+=exact==c["gold"]
            result["adaptive_correct"]+=adapt==c["gold"]
            result["naive_unsupported_allow"]+=naive=="ALLOW" and c["gold"]!="ALLOW"
            result["guarded_unsupported_allow"]+=guarded=="ALLOW" and c["gold"]!="ALLOW"
            for name,rows in [("full",full),("complete",complete),("initial",initial),("adaptive",final)]:
                result[name+"_bytes"]+=len(wire(rows))
            result["adaptive_lookups"]+=len(lookups)
            result["details"].append(dict(id=c["id"],gold=c["gold"],full=len(full),eligible=len(complete),
                initial=len(initial),omitted=lookups,naive=naive,guarded=guarded,complete=exact,adaptive=adapt))
    return result
