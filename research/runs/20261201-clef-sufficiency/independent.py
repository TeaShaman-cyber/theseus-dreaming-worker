"""Recompute both hosted model outcomes directly from original probability vectors."""
from collections import Counter
import json
from pathlib import Path
import statistics
import sys

MODELS=("clef-flash","clef")
TOPICS=("time","all","threshold","actor","condition","revision")
LABELS=("S","C","N")
GOLD={f"{t}/{g}/{l}":g for t in TOPICS for g in LABELS for l in ("en","ru")}


def top(p,labels):
    assert set(p)==set(labels) and abs(sum(p.values())-1)<1e-5
    assert all(type(v) in (float,int) and 0<=v<=1 for v in p.values())
    winners=[k for k in labels if p[k]==max(p.values())]
    return winners[0] if len(winners)==1 else None


def measure(keys,values):
    rel={k:values[k][0] for k in keys}
    levels={k:values[k][1] for k in keys}
    decisions={k:rel[k] if levels[k]=="2" and rel[k] in ("S","C") else "DEFER" for k in keys}
    n={k for k in keys if GOLD[k]=="N"}
    d=set(keys)-n
    return dict(observed=len(keys),relation_correct=sum(rel[k]==GOLD[k] for k in keys),
        neutral_correct=sum(rel[k]=="N" for k in n),
        contradiction_correct=sum(rel[k]=="C" and GOLD[k]=="C" for k in keys),
        sufficiency_correct=sum(levels[k] in ("0","1") for k in n)+sum(levels[k]=="2" for k in d),
        neutral_full=sum(levels[k]=="2" for k in n),
        correct_decisive=sum(decisions[k]==GOLD[k] for k in d),
        false_decisive=sum(decisions[k] in ("S","C") and decisions[k]!=GOLD[k] for k in keys),
        neutral_deferred=sum(decisions[k]=="DEFER" for k in n),
        decisive_deferred=sum(decisions[k]=="DEFER" for k in d))


def audit(data,summary):
    h,*rows=[json.loads(l) for l in data.splitlines()]
    assert h["protocol"]=="clef-sufficiency-v1" and h["hosted_revision"]=="UNKNOWN"
    expected=list(GOLD)
    for i in range(2,len(expected),4):
        expected[i:i+2]=expected[i:i+2][::-1]
    assert [(r["case"],r["model"]) for r in rows]==[(k,m) for m in MODELS for k in expected]
    values={m:{} for m in MODELS}
    costs={}
    latency={}
    for m in MODELS:
        selected=[r for r in rows if r["model"]==m]
        for r in selected:
            x=r["response"]
            assert x["success"] is True and x["errors"]==[]
            a=x["result"]["answers"]
            rel=top(a["relation"]["probabilities"],LABELS)
            level=top(a["sufficient"]["probabilities"],("0","1","2"))
            values[m][r["case"]]=(rel,level)
            assert x["result"]["usage"]["output_tokens"]==0
        ts=[r["latency_ns"] for r in selected]
        costs[m]=dict(calls=len(selected),input_tokens=sum(r["response"]["result"]["usage"]["input_tokens"] for r in selected),latency_ns=sum(ts))
        latency[m]=dict(median_ns=statistics.median(ts),min_ns=min(ts),max_ns=max(ts))
    result=dict(models={m:measure(list(GOLD),values[m]) for m in MODELS},costs=costs,
        languages={l:{m:measure([k for k in GOLD if k.endswith("/"+l)],values[m]) for m in MODELS} for l in ("en","ru")})
    assert result==json.loads(summary)["result"]
    return dict(result=result,latency=latency,cases={k:dict(gold=g,**{m:dict(relation=values[m][k][0],level=values[m][k][1]) for m in MODELS}) for k,g in GOLD.items()})


if __name__=="__main__":
    print(json.dumps(audit(sys.stdin.buffer.read(1024*1024+1),Path(__file__).with_name("summary.json").read_bytes()),sort_keys=True,indent=2))
