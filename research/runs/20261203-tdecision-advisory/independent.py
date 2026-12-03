"""Independent audit of matched Phi4 responses and physical inference journal."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/"20261202-tdecision"/"ss-retrieval.json"
SOURCE_SHA="4cb0022b929d35ec13ae0dd6c86d66c7e7fe850270332b2205ee78d257739f77"
ARMS=("recall","hybrid","hybrid_cross")
CONDITIONS=("plain","sham","actual")
LETTERS="ABCEF"
GOOD={"grounded","deferred_incomplete"}


def require(ok,why):
    if not ok:
        raise ValueError(why)


def expected(retrieval):
    require(hashlib.sha256(retrieval).hexdigest()==SOURCE_SHA,"retrieval hash")
    rows=[r for r in json.loads(retrieval)["results"] if r["query"]!="exact"]
    packets=[(r["query"],a,r["orders"][a][:5],set(r["gold"]))
             for i,r in enumerate(rows) for a in ARMS[i%3:]+ARMS[:i%3]]
    return [(q,a,v,ids,gold) for i,(q,a,ids,gold) in enumerate(packets)
            for v in CONDITIONS[i%3:]+CONDITIONS[:i%3]]


def verdict(row,ids,gold):
    available=bool(gold) and gold<=set(ids)
    if not ids:
        require(row["kind"]=="deterministic" and row["decision"]=="D"
                and row["reason"]=="empty-packet" and "response" not in row,"structural bypass")
        return "deferred_incomplete"
    require(row["kind"]=="model","model row")
    response=row["response"]
    require(response["model"]=="phi4-mini-q4" and len(response["choices"])==1,"model identity")
    c=response["choices"][0]
    text=c["message"]["content"].strip()
    if c["finish_reason"]!="stop":
        return "invalid"
    if text=="D":
        return "missed_available" if available else "deferred_incomplete"
    index=dict(zip(LETTERS,ids))
    if len(text)!=2 or len(set(text))!=2 or not set(text)<=set(index):
        return "invalid"
    return "grounded" if {index[x] for x in text}==gold else "wrong_selection"


def journal_for(row):
    ident={k:row[k] for k in ("query","arm","condition","payload_sha")}
    return [dict(kind="start",**ident,preflight_tokens=row["preflight_tokens"]),
            dict(kind="result",row=row)]


def aggregate(records):
    counts=Counter(dict(observed=0,available=0,grounded=0,wrong_selection=0,
        deferred_incomplete=0,missed_available=0,invalid=0,wrong_incomplete=0,
        physical_calls=0,input_tokens=0,output_tokens=0,latency_ns=0))
    for p,r,outcome in records:
        ids,gold=p[3:]
        available=bool(gold) and gold<=set(ids)
        counts.update(observed=1,available=int(available),wrong_incomplete=int(not available and outcome=="wrong_selection"))
        counts[outcome]+=1
        if ids:
            u=r["response"]["usage"]
            require(u["prompt_tokens"]==r["preflight_tokens"] and
                u["prompt_tokens"]+u["completion_tokens"]==u["total_tokens"],"accounting")
            counts.update(physical_calls=1,input_tokens=u["prompt_tokens"],
                          output_tokens=u["completion_tokens"],latency_ns=r["latency_ns"])
    return dict(counts)


def compare(by):
    return {v:dict(Counter(("correct" if r[v] in GOOD else "incorrect")+"_to_"+
                           ("correct" if r["actual"] in GOOD else "incorrect")
                           for r in by.values())) for v in ("plain","sham")}


def audit(data,journal,retrieval):
    head,*rows,final=[json.loads(line) for line in data.splitlines()]
    require(head["protocol"]=="tdecision-advisory-v1" and head["retrieval_sha"]==SOURCE_SHA,"header")
    order=expected(retrieval)
    require(len(rows)==len(order)==153,"row count")
    require([(r["query"],r["arm"],r["condition"]) for r in rows]==[p[:3] for p in order],"roster order")
    records=[(p,r,verdict(r,*p[3:])) for p,r in zip(order,rows,strict=True)]
    neural=[r for p,r,_ in records if p[3]]
    require(len(neural)==129,"call count")
    require([json.loads(line) for line in journal.splitlines()]==
            [j for r in neural for j in journal_for(r)],"journal parity")
    by={}
    for p,r,outcome in records:
        by.setdefault(p[:2],{})[p[2]]=outcome
    result=dict(observed_rows=153,physical_calls=129,
        conditions={v:aggregate([x for x in records if x[0][2]==v]) for v in CONDITIONS},
        arms={a:{v:aggregate([x for x in records if x[0][1:3]==(a,v)]) for v in CONDITIONS} for a in ARMS},
        paired=compare(by),per_case=[dict(query=q,arm=a,outcomes=vs) for (q,a),vs in by.items()])
    require(final==dict(kind="summary",result=result),"independent summary parity")
    return result


if __name__=="__main__":
    if len(sys.argv)!=1:
        raise SystemExit("independent.py does not accept arguments")
    print(json.dumps(audit((HERE/"receipt.jsonl").read_bytes(),
        (HERE/"attempts.jsonl").read_bytes(),SOURCE.read_bytes()),sort_keys=True,indent=2))
