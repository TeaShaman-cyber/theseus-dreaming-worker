"""Recompute the paired diagnostic from raw model distributions and frozen labels."""
from collections import Counter
import json
from pathlib import Path
import sys

MODELS=("clef-flash","clef")
ARMS=("ru","azure","en")
LABELS=("S","C","N")
KEYS=[f"{t}/{g}/ru" for t in ("time","all","threshold","actor","condition","revision") for g in LABELS]
GOLD={k:k.split("/")[1] for k in KEYS}


def argmax(prob,labels):
    assert set(prob)==set(labels) and abs(sum(prob.values())-1)<1e-5
    assert all(type(v) in (float,int) and 0<=v<=1 for v in prob.values())
    winners=[k for k in prob if prob[k]==max(prob.values())]
    return winners[0] if len(winners)==1 else None


def measure(values):
    counts=Counter()
    for k,(relation,level) in values.items():
        gold=GOLD[k]
        outcome=relation if level=="2" and relation in ("S","C") else "DEFER"
        counts["observed"]+=1
        counts["relation_correct"]+=relation==gold
        counts["neutral_correct"]+=gold=="N" and relation=="N"
        counts["contradiction_correct"]+=gold=="C" and relation=="C"
        counts["sufficiency_correct"]+=level is not None and (level=="2")== (gold!="N")
        counts["neutral_full"]+=gold=="N" and level=="2"
        counts["correct_decisive"]+=gold!="N" and outcome==gold
        counts["false_decisive"]+=outcome in ("S","C") and outcome!=gold
        counts["neutral_deferred"]+=gold=="N" and outcome=="DEFER"
        counts["decisive_deferred"]+=gold!="N" and outcome=="DEFER"
    return {k:counts[k] for k in ("observed","relation_correct","neutral_correct","contradiction_correct",
        "sufficiency_correct","neutral_full","correct_decisive","false_decisive","neutral_deferred","decisive_deferred")}


def correct(values):
    return {k for k,(r,l) in values.items()
            if (r if l=="2" and r in ("S","C") else "DEFER")==("DEFER" if GOLD[k]=="N" else GOLD[k])}


def audit(data,summary):
    head,*rows=[json.loads(line) for line in data.splitlines()]
    assert head["protocol"]=="azure-translation-control-v1"
    expected=[(k,m,a) for m in MODELS for i,k in enumerate(KEYS) for a in ARMS[i%3:]+ARMS[:i%3]]
    assert [(r["case"],r["model"],r["arm"]) for r in rows]==expected
    models={}
    costs={}
    matched={}
    details={}
    for m in MODELS:
        vals={}
        costs[m]={}
        for a in ARMS:
            selected=[r for r in rows if (r["model"],r["arm"])==(m,a)]
            vals[a]={}
            for r in selected:
                envelope=r["response"]
                assert envelope["success"] is True and envelope["errors"]==[]
                result=envelope["result"]
                answers=result["answers"]
                vals[a][r["case"]]=(argmax(answers["relation"]["probabilities"],LABELS),
                                   argmax(answers["sufficient"]["probabilities"],("0","1","2")))
                assert result["usage"]["output_tokens"]==0
            costs[m][a]=dict(calls=len(selected),input_tokens=sum(r["response"]["result"]["usage"]["input_tokens"] for r in selected),
                             latency_ns=sum(r["latency_ns"] for r in selected))
        models[m]={a:measure(v) for a,v in vals.items()}
        sets={a:correct(v) for a,v in vals.items()}
        matched[m]={}
        for a,b in (("ru","azure"),("azure","en"),("ru","en")):
            x,y=sets[a],sets[b]
            matched[m][a+"_to_"+b]=dict(observed=len(KEYS),both_correct=len(x&y),improved=len(y-x),
                                       regressed=len(x-y),neither=len(set(KEYS)-(x|y)))
        details[m]={k:dict(gold=GOLD[k],**{a:dict(relation=vals[a][k][0],level=vals[a][k][1],correct=k in sets[a]) for a in ARMS}) for k in KEYS}
    result=dict(models=models,costs=costs,matched=matched)
    assert result==json.loads(summary)["result"]
    return dict(result=result,cases=details)


if __name__=="__main__":
    print(json.dumps(audit(sys.stdin.buffer.read(1024*1024+1),Path(__file__).with_name("summary.json").read_bytes()),
                     sort_keys=True,indent=2))
