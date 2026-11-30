"""Finite transitive refresh control; no model, timing or production claims."""
from copy import deepcopy
import json

from dependent import refresh
from test_dependent import independent, node


def transitions():
    s = {"scope": "r1", "coverage": "COMPLETE", "sources": {}, "nodes": {}, "edges": []}
    # Sixteen independent six-node diamonds/chains with one shared leaf per group.
    for i in range(16):
        a,b,c,x,y,z = [f"{i:02}/{n}" for n in "abcxyz"]
        s["sources"].update({a:"T", b:"T", c:"U"})
        s["nodes"].update({a:node(source=a), b:node(source=b), c:node(source=c),
                           x:node((a,b)), y:node((x,c)), z:node((c,))})
    def take(name, *, omit=False):
        s["edges"] = [[k,d] for k,n in s["nodes"].items() for d in n["deps"]]
        if omit:
            s["edges"].pop()
        return name, deepcopy(s)
    yield take("initial")
    yield take("unchanged")
    s["sources"]["00/a"] = "T|new provenance"
    yield take("same value new source")
    s["sources"]["00/a"] = "F|refutation"
    yield take("changed value")
    s["nodes"]["00/a"]["version"] = "v2"
    yield take("changed interpretation version")
    s["nodes"]["00/x"]["deps"].append("00/y")
    yield take("cycle")
    s["nodes"]["00/x"]["deps"].remove("00/y")
    yield take("cycle repaired")
    del s["sources"]["00/b"]
    yield take("source missing")
    s["sources"]["00/b"] = "T|restored"
    yield take("source restored")
    yield take("missing edge", omit=True)
    yield take("edge restored")
    s["coverage"] = "STALE"
    yield take("stale coverage")
    s["coverage"] = "COMPLETE"
    yield take("coverage restored")
    s["nodes"]["00/x"]["deps"] = ["00/b","00/c"]
    yield take("rewired dependency")
    s["scope"] = "r2"
    yield take("scope changed")
    yield take("unchanged new scope")


def report():
    modes = ("full", "exact", "value")
    totals = {m: {"computed":0,"hits":0,"artifact_mismatches":0,
                  "value_mismatches":0,"blocked":0} for m in modes}
    caches = {m:{} for m in modes}
    events = []
    for label, s in transitions():
        expected, unavailable = independent(s)
        details = {}
        for m in modes:
            r = refresh(s, caches[m], m)
            caches[m] = r["candidates"]
            if r["unassessed"] != unavailable:
                raise ValueError("coverage mismatch")
            mismatches = sum(r["candidates"].get(k) != expected.get(k)
                             for k in r["candidates"].keys() | expected.keys())
            values = {k:v["value"] for k,v in r["candidates"].items()}
            gold_values = {k:v["value"] for k,v in expected.items()}
            value_errors = sum(values.get(k)!=gold_values.get(k)
                               for k in values.keys() | gold_values.keys())
            if m != "value" and mismatches:
                raise ValueError("full oracle mismatch")
            d = {"computed":r["computed"],"hits":r["hits"],"artifact_mismatches":mismatches,
                 "value_mismatches":value_errors,"blocked":int(r["status"]=="BLOCKED")}
            for k,v in d.items():
                totals[m][k]+=v
            details[m] = d
        events.append({"event":label,"nodes":len(s["nodes"]),
                       "unassessed":unavailable,"arms":details})
    return {"kind":"DETERMINISTIC_TRANSITIVE_REFRESH_CONTROL","snapshots":len(events),
            "arms":totals,"events":events}


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True))
