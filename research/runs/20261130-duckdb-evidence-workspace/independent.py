"""Independent observation audit: no SQL execution and no primary evaluator calls."""
import collections
import hashlib
import json
import sys
from fixtures import CASES
from pilot import SYSTEM, HEADER

def encode(x):
    return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()

def scoped(case):
    c=case["context"]
    return sorted([r for r in case["rows"] if r["atom"] in "ABC" and
        r["subject"]==c["subject"] and r["revision"]==c["revision"] and
        r["role"]=="independent-"+r["atom"] and c["now"]-c["maxAge"]<=r["observedAt"]<=c["now"]
        and r["kind"]=="receipt" and r["schema"]=="receipt/1" and r["status"] in ("passed","failed","pending")],
        key=lambda r:r["id"])

def justify(visible,all_eligible):
    states={}
    for atom in "ABC":
        expected={r["id"]:r["status"] for r in all_eligible if r["atom"]==atom}
        got={r["id"]:r["status"] for r in visible if r["id"] in expected}
        if got!=expected:states[atom]=None;continue
        distinct=set(got.values())
        states[atom]={"passed":"T","failed":"F","pending":"U"}[next(iter(distinct))] if len(distinct)==1 else "U"
    if "F" in states.values():return "DENIED",states
    if None in states.values():return None,states
    return ("ALLOW" if set(states.values())=={"T"} else "DEFER"),states

def audit(data):
    if not isinstance(data,bytes) or len(data)>1024*1024:
        raise ValueError("receipt byte bound")
    records=[json.loads(line) for line in data.splitlines()]
    h=records[0]
    assert h["source_sha"]=="5c2f31d57375e5732175769d8294ad404de45b34"
    assert h["run_id"]=="46508504115" and h["run_attempt"]=="1"
    assert all(h[k]==v for k,v in HEADER.items())
    terminal=records[-1]
    assert terminal["kind"]=="summary"
    rows=records[1:-1]
    summaries=terminal["result"]["results"]
    groups=collections.defaultdict(list)
    for r in rows:groups[r["case"],r["arm"]].append(r)
    totals={arm:collections.Counter() for arm in ("full","scoped","adaptive")}
    arm_order=("full","scoped","adaptive")
    expected=[(c["id"],a) for i,c in enumerate(CASES) for a in arm_order[i%3:]+arm_order[:i%3]]
    assert list(groups)==expected[:len(groups)]
    assert len(summaries)==len(groups)
    for s in summaries:
        c=next(c for c in CASES if c["id"]==s["case"])
        arm=s["arm"];eligible=scoped(c)
        assert justify(eligible,eligible)[0]==c["gold"]
        if arm=="full":visible=list(c["rows"])
        elif arm=="scoped":visible=eligible[:]
        else:
            visible=[]
            for a in "ABC":
                matching=[r for r in eligible if r["atom"]==a]
                if matching:visible.append(matching[0])
            visible.sort(key=lambda r:r["id"])
        lookups=[];provisional=None;delivered=0;status="PARTIAL"
        attempts=groups[c["id"],arm]
        sums=collections.Counter()
        for i,r in enumerate(attempts):
            assert status=="PARTIAL"
            assert r["step"]==i and i<(4 if arm=="adaptive" else 1)
            ids={r["id"] for r in visible}
            counts={a:{"total":sum(x["atom"]==a for x in eligible),
                       "seen":sum(x["atom"]==a and x["id"] in ids for x in eligible)} for a in "ABC"}
            available=[a for a in "ABC" if arm=="adaptive" and a not in lookups]
            packet={"context":c["context"],"rows":visible,"coverage":counts,"queryable":available}
            payload={"model":HEADER["model"],"messages":[{"role":"system","content":SYSTEM},{"role":"user","content":encode(packet).decode()}],
                      "temperature":0,"seed":7,"max_tokens":8,"stream":False,"cache_prompt":False,"grammar":"root ::= ["+"YNUX"+"".join(available)+"]"}
            assert hashlib.sha256(encode(payload)).hexdigest()==r["wire_sha"]
            delivered+=len(encode(visible))
            sums["calls"]+=1;sums["latency_ms"]+=r["latency_ms"]
            if r["total_tokens"] is not None:
                assert r["prompt_tokens"]==r["preflight_tokens"] and r["prompt_tokens"]+r["output_tokens"]==r["total_tokens"]
                for key in ("prompt_tokens","output_tokens","total_tokens"):sums[key]+=r[key]
            else:sums["unknown_usage"]+=1
            if r["status"]!=200 or r["model"]!=HEADER["model"] or r["error"] is not None or r["total_tokens"] is None:
                status="TRANSPORT_BLOCKED";continue
            raw=r["raw"]
            if r["finish"]!="stop" or not isinstance(raw,str) or len(raw)!=1:status="REJECTED_OUTPUT";continue
            if raw in "YNU":
                provisional={"Y":"ALLOW","N":"DENIED","U":"DEFER"}[raw];status="VERDICT";continue
            if raw=="X":status="ABSTAIN";continue
            if raw not in available:status="QUERY_REJECTED";continue
            visible=sorted({x["id"]:x for x in visible+[e for e in eligible if e["atom"]==raw]}.values(),key=lambda x:x["id"])
            lookups.append(raw)
        if status=="PARTIAL" and len(attempts)==(4 if arm=="adaptive" else 1):status="BUDGET"
        justified,states=justify(visible,eligible)
        guarded=provisional if provisional is not None and provisional==justified else None
        assert s["status"]==status and s["provisional"]==provisional and s["guarded"]==guarded
        assert s["lookups"]==lookups and s["states"]==states and s["delivered_bytes"]==delivered
        assert s["omitted"]==[a for a in "ABC" if sum(x["atom"]==a for x in eligible)>sum(x["atom"]==a and x["id"] in {v["id"] for v in visible} for x in eligible)]
        assert s["calls"]==sums["calls"] and s["latency_ms"]==sums["latency_ms"]
        assert s["raw_correct"]==(provisional==c["gold"]) and s["guarded_correct"]==(guarded==c["gold"])
        assert s["false_allow"]==(provisional=="ALLOW" and c["gold"]!="ALLOW")
        assert s["unsupported_allow"]==(provisional=="ALLOW" and justified!="ALLOW")
        for key in ("prompt_tokens","output_tokens","total_tokens"):assert s[key]==(None if sums["unknown_usage"] else sums[key])
        totals[arm].update(cells=1,calls=s["calls"],lookups=len(lookups),raw_correct=int(s["raw_correct"]),
                          guarded_correct=int(s["guarded_correct"]),false_allow=int(s["false_allow"]),
                          unsupported_allow=int(s["unsupported_allow"]),delivered_bytes=delivered,latency_ms=s["latency_ms"])
        for key in ("prompt_tokens","output_tokens","total_tokens"):
            if s[key] is not None:totals[arm][key]+=s[key]
            else:totals[arm]["unknown_usage"]+=1
        print(c["id"],arm,"actions",[r["raw"] for r in attempts],"gold",c["gold"],"provisional",provisional,"guarded",guarded,"omitted",s["omitted"],"tokens",s["total_tokens"])
    for arm,values in totals.items():
        expected=terminal["result"]["arms"][arm]
        for k,v in values.items():
            if k=="unknown_usage":continue
            if k in ("prompt_tokens","output_tokens","total_tokens") and values["unknown_usage"]:assert expected[k] is None
            else:assert expected[k]==v,(arm,k,expected[k],v)
    print("INDEPENDENT REPLAY PASS",json.dumps(totals,sort_keys=True))
if __name__=="__main__":audit(sys.stdin.buffer.read(1024*1024+1))
