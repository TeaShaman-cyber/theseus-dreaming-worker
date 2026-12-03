"""Recompute the matched hosted-model outcomes without model imports."""
import hashlib
import json
import math
from pathlib import Path

HERE=Path(__file__).resolve().parent
MODELS=("clef-flash","clef")
LABELS=("REUSE","REVIEW","UNCERTAIN")


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def audit():
    raw=(HERE.parent/"20261203-public-knowledge-refresh/fixture.json").read_bytes()
    fixture=json.loads(raw)
    header,*rows=[json.loads(line) for line in (HERE/"receipt.jsonl").read_bytes().splitlines()]
    require(header["fixture_sha"]==hashlib.sha256(raw).hexdigest(),"fixture identity")
    require(header["source_sha"]=="26b1ae95e600bc9cb5ac1469f4191693bb067690","source identity")
    cases=fixture["cases"]
    order=[(c,m) for m in MODELS for c in cases if c["prior"]!=c["event"]]
    require(len(rows)==len(order)==22,"complete roster")
    picks={m:{c["id"]:"REUSE" for c in cases if c["prior"]==c["event"]} for m in MODELS}
    costs={m:dict(calls=0,input_tokens=0,latency_ns=0) for m in MODELS}
    for (c,m),r in zip(order,rows,strict=True):
        require((r["case"],r["model"])==(c["id"],m),"row identity")
        response=r["response"]
        require(response["success"] is True and response["errors"]==[],"provider envelope")
        result=response["result"]
        require(result["model"] in (m,"@cf/cloudflare/"+m),"model")
        a=result["answers"]["refresh"]
        p=a["probabilities"]
        require(set(p)==set(LABELS) and all(0<=v<=1 for v in p.values()),"probability labels")
        require(math.isclose(sum(p.values()),1,abs_tol=1e-5),"probability sum")
        winners=[k for k in LABELS if p[k]==max(p.values())]
        require(a["choice"] in winners,"choice")
        picks[m][c["id"]]=winners[0] if len(winners)==1 else "UNCERTAIN"
        costs[m]["calls"]+=1
        costs[m]["input_tokens"]+=result["usage"]["input_tokens"]
        costs[m]["latency_ns"]+=r["latency_ns"]
    models={}
    for m in MODELS:
        counts=dict.fromkeys(("safe_reuse","missed_review","correct_review","unnecessary_review","review_calls"),0)
        per_case={}
        for c in cases:
            choice=picks[m][c["id"]]
            action="REUSE" if choice=="REUSE" else "REVIEW"
            gold=c["gold"]
            label=("safe_reuse" if gold=="REUSE" else "missed_review") if action=="REUSE" else ("correct_review" if gold=="REVIEW" else "unnecessary_review")
            counts[label]+=1
            counts["review_calls"]+=action=="REVIEW"
            per_case[c["id"]]=dict(gold=gold,choice=choice,action=action,outcome=label)
        models[m]=dict(outcomes=dict(counts,per_case=per_case),**costs[m])
    saved=json.loads((HERE/"summary.json").read_bytes())
    require(saved["status"]=="COMPLETE" and saved["result"]["models"]==models,"summary parity")
    return dict(status="COMPLETE",observed_calls=len(rows),models=models)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2))
