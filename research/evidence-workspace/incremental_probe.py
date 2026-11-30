"""Deterministic fanout control; no model, timing or production claims."""
import copy
import hashlib
import json

from incremental import Refresh
from test_incremental import oracle, policy, premise


def snapshot():
    s={"coverage":"COMPLETE","premises":{},"policies":{}}
    # 32 disjoint dependency groups, four decisions per group.
    for i in range(32):
        ids={a:f"group/{i:02}/{a}" for a in "ABCD"}
        for a,pid in ids.items():
            s["premises"][pid]=premise("T" if a!="D" else "F",pid)
        for j,terms in enumerate(([["A","B"],["C","D"]],[["A","C"]],
                                   [["A","D"],["B","C"]],[["A"]])):
            atoms={a for term in terms for a in term}
            s["policies"][f"p/{i:02}/{j}"]=policy(terms,{a:ids[a] for a in sorted(atoms)},f"rule/{i}/{j}")
    return s


def transitions():
    s=snapshot()
    yield "initial",copy.deepcopy(s)
    yield "no change",copy.deepcopy(s)
    s["premises"]["group/00/A"]=premise("T","group/00/A","new source same T")
    yield "provenance only",copy.deepcopy(s)
    s["premises"]["unused"]=premise("U","unrelated")
    yield "unrelated addition",copy.deepcopy(s)
    s["premises"]["group/00/A"]=premise("F","group/00/A","refutation")
    yield "state change",copy.deepcopy(s)
    del s["premises"]["group/00/A"]
    yield "binding removal",copy.deepcopy(s)
    s["premises"]["group/00/A"]=premise("U","new reference")
    yield "binding restoration",copy.deepcopy(s)
    s["policies"]["p/00/3"]=policy([["A"]],{"A":"group/01/A"},"changed rule")
    yield "policy identity and dependency change",copy.deepcopy(s)
    del s["policies"]["p/00/3"]
    yield "policy removal",copy.deepcopy(s)
    s["policies"]["p/00/3"]=policy([["A"]],{"A":"group/00/A"},"restored rule")
    yield "policy addition",copy.deepcopy(s)
    s["coverage"]="PARTIAL"
    yield "coverage lost",copy.deepcopy(s)
    yield "unchanged partial",copy.deepcopy(s)
    s["coverage"]="STALE"
    yield "stale coverage",copy.deepcopy(s)
    s["coverage"]="COMPLETE"
    yield "coverage restored",copy.deepcopy(s)
    for i in range(32):
        pid=f"group/{i:02}/A"
        s["premises"][pid]=premise("T",pid,"bulk refresh")
    yield "all groups changed",copy.deepcopy(s)
    s["premises"]["group/31/A"]=premise("U","final reference")
    yield "one group changed",copy.deepcopy(s)


def report():
    r=Refresh()
    events=[]
    previous={}
    provenance_only=0
    for name,s in transitions():
        observed=r.apply(s)
        expected=oracle(s)
        if observed["results"]!=expected:
            raise ValueError("incremental/full mismatch: "+name)
        changed_same=sum(previous[k]!=v and previous[k]["decision"]==v["decision"]
                         for k,v in expected.items() if k in previous)
        if name=="provenance only":
            provenance_only=changed_same
        encoded=json.dumps(expected,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
        events.append({"event":name,"policies":len(expected),"evaluated":len(observed["evaluated"]),
                       "removed":len(observed["removed"]),"changed_premises":len(observed["changed_premises"]),
                       "premise_comparisons":observed["premise_comparisons"],"policy_comparisons":observed["policy_comparisons"],
                       "unchanged_verdict_changed_result":changed_same,
                       "unassessed":sum(v["decision"] is None for v in expected.values()),
                       "result_sha256":hashlib.sha256(encoded).hexdigest()})
        previous=expected
    return {"kind":"DETERMINISTIC_INCREMENTAL_CONTROL","initial_policies":128,
            "transitions":len(events),"mismatches":0,
            "full_evaluated":sum(e["policies"] for e in events),
            "incremental_evaluated":sum(e["evaluated"] for e in events),
            "premise_comparisons":sum(e["premise_comparisons"] for e in events),
            "policy_comparisons":sum(e["policy_comparisons"] for e in events),
            "provenance_only_result_changes":provenance_only,"events":events}


if __name__=="__main__":
    print(json.dumps(report(),indent=2,sort_keys=True))
