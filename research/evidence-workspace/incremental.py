"""Research-only refresh of exact, already-bound premise snapshots."""
from copy import deepcopy
import re

import duckdb

from certificates import analytical, normalize, STATES
from graph_policy_probe import verdict

MAX_POLICIES = 256
MAX_PREMISES = 1536
MAX_REFS = 32
COVERAGE = ("COMPLETE","PARTIAL","STALE")


def ident(value):
    return type(value) is str and 0 < len(value) <= 256


def digest(value):
    return type(value) is str and re.fullmatch(r"[a-f0-9]{64}",value) is not None


def validate(s):
    if type(s) is not dict or set(s) != {"coverage","premises","policies"} or s["coverage"] not in COVERAGE:
        raise ValueError("snapshot shape or coverage")
    for key,cap in (("premises",MAX_PREMISES),("policies",MAX_POLICIES)):
        if type(s[key]) is not dict or len(s[key])>cap or not all(ident(k) for k in s[key]):
            raise ValueError("snapshot roster")
    for p in s["premises"].values():
        if type(p) is not dict or set(p)!={"state","refs"} or p["state"] not in STATES:
            raise ValueError("premise shape")
        refs=p["refs"]
        if type(refs) is not dict or not 1<=len(refs)<=MAX_REFS or not all(ident(k) and digest(v) for k,v in refs.items()):
            raise ValueError("reference identity")
    for p in s["policies"].values():
        if type(p) is not dict or set(p)!={"terms","bindings","source_sha"} or not digest(p["source_sha"]):
            raise ValueError("policy shape")
        _,atoms=normalize(p["terms"])
        if type(p["bindings"]) is not dict or set(p["bindings"])!=set(atoms) or not all(ident(v) for v in p["bindings"].values()):
            raise ValueError("binding roster")


def changed(old,new):
    return {k for k in old.keys()|new.keys() if old.get(k)!=new.get(k)}


def sql_dependents(old,new,dirty):
    if not dirty:
        return set()
    rows={(pid,ref) for catalog in (old,new) for pid,p in catalog.items()
          for ref in p["bindings"].values()}
    if not rows:
        return set()
    with duckdb.connect(":memory:",config={"enable_external_access":"false","threads":1}) as db:
        db.execute("CREATE TABLE dependencies(policy VARCHAR,premise VARCHAR); CREATE TABLE changed(premise VARCHAR)")
        db.executemany("INSERT INTO dependencies VALUES (?,?)",sorted(rows))
        db.executemany("INSERT INTO changed VALUES (?)",[(x,) for x in sorted(dirty)])
        return {r[0] for r in db.execute("SELECT DISTINCT policy FROM dependencies JOIN changed USING(premise)").fetchall()}


def memory_dependents(old,new,dirty):
    if not dirty:
        return set()
    return {pid for catalog in (old,new) for pid,p in catalog.items()
            if dirty.intersection(p["bindings"].values())}


DEPENDENCIES = {"sql":sql_dependents,"memory":memory_dependents}


def evaluate(s,p):
    bound={a:s["premises"].get(ref) for a,ref in sorted(p["bindings"].items())}
    result={"policy":p,"coverage":s["coverage"],"bound":bound,"decision":None,"certificates":[]}
    if s["coverage"]!="COMPLETE" or any(v is None for v in bound.values()):
        return result
    known={a:v["state"] for a,v in bound.items()}
    result["decision"]=verdict(known,p["terms"])
    result["certificates"]=[list(c) for c in analytical(p["terms"],known)]
    return result


class Refresh:
    """Full snapshot diff; cache is process-local derived state only."""
    def __init__(self,method="memory"):
        if method not in DEPENDENCIES:
            raise ValueError("unknown dependency method")
        self._dependents=DEPENDENCIES[method]
        if duckdb.__version__!="1.4.3":
            raise ValueError("engine identity")
        self._previous={"coverage":"PARTIAL","premises":{},"policies":{}}
        self._results={}

    def apply(self,snapshot):
        s=deepcopy(snapshot)
        validate(s)
        old=self._previous
        dirty=changed(old["premises"],s["premises"])
        changed_policies=changed(old["policies"],s["policies"])
        affected=changed_policies | self._dependents(old["policies"],s["policies"],dirty)
        if old["coverage"]!=s["coverage"]:
            affected.update(s["policies"])
        evaluated=sorted(affected & s["policies"].keys())
        removed=sorted(old["policies"].keys()-s["policies"].keys())
        results={pid:self._results[pid] for pid in s["policies"] if pid not in affected}
        for pid in evaluated:
            results[pid]=evaluate(s,s["policies"][pid])
        self._previous=s
        self._results=results
        return deepcopy({"results":results,"evaluated":evaluated,"removed":removed,
                         "changed_premises":sorted(dirty),"changed_policies":sorted(changed_policies),
                         "premise_comparisons":len(old["premises"].keys()|s["premises"].keys()),
                         "policy_comparisons":len(old["policies"].keys()|s["policies"].keys())})
