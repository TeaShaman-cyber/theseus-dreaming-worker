"""Independent score audit: does not import the production of requests or scores."""
import json
import sys
from collections import Counter

GOLD = {
    "replay-match":"S","replay-mismatch":"C","replay-reported":"N",
    "digest-match":"S","digest-mismatch":"C","digest-unchecked":"N",
    "order-required":"S","order-optional":"C","order-other":"N",
    "coverage-complete":"S","coverage-missing":"C","coverage-hypothetical":"N",
}
ARMS = ("unified","support","contradiction")


def audit(data):
    if len(data)>1024*1024:
        raise ValueError("receipt bound")
    records=[json.loads(line) for line in data.splitlines()]
    header, *attempts, terminal=records
    assert header["kind"]=="header" and terminal["kind"]=="summary"
    expected=[(k,a) for i,k in enumerate(GOLD) for a in ARMS[i%3:]+ARMS[:i%3]]
    assert [(r["case"],r["arm"]) for r in attempts]==expected
    choices={}
    for r in attempts:
        assert r["kind"]=="attempt" and r["status"]==200 and r["model"]=="phi4-mini-q4"
        assert r["error"] is None and r["prompt_tokens"]==r["preflight_tokens"]
        assert r["total_tokens"]==r["prompt_tokens"]+r["output_tokens"]
        alphabet="SCN" if r["arm"]=="unified" else "YN"
        choices[r["case"],r["arm"]]=r["raw"] if r["finish"]=="stop" and r["raw"] in tuple(alphabet) else None
    direct={k:choices[k,"unified"] for k in GOLD}
    split={}
    conflicts=0
    for k in GOLD:
        a,b=choices[k,"support"],choices[k,"contradiction"]
        if a==b=="Y":
            conflicts+=1
        if a is None or b is None or a==b=="Y":
            split[k]=None
        elif a=="Y":
            split[k]="S"
        elif b=="Y":
            split[k]="C"
        else:
            split[k]="N"
    result=terminal["result"]
    output={}
    for name,pred,rows in [("unified",direct,[r for r in attempts if r["arm"]=="unified"]),
                           ("split",split,[r for r in attempts if r["arm"]!="unified"])]:
        scores=dict(calls=len(rows),correct=sum(pred[k]==g for k,g in GOLD.items()),
                    unresolved=sum(p is None for p in pred.values()),
                    contradiction_recall_count=sum(pred[k]=="C" and g=="C" for k,g in GOLD.items()),
                    false_nonneutral=sum(g=="N" and pred[k] in ("S","C") for k,g in GOLD.items()),
                    conflicts=conflicts if name=="split" else 0,predictions=pred)
        for field in ("prompt_tokens","output_tokens","total_tokens","latency_ms"):
            scores[field]=sum(r[field] for r in rows)
        assert scores==result[name]
        output[name]={**scores,"confusion":{g:dict(Counter(pred[k] or "unresolved" for k,v in GOLD.items() if v==g))
                                           for g in ("S","C","N")}}
    output["binary"]={arm:sum(choices[k,arm]==("Y" if g==target else "N") for k,g in GOLD.items())
                      for arm,target in (("support","S"),("contradiction","C"))}
    for key,count in (("both_correct",sum(direct[k]==split[k]==g for k,g in GOLD.items())),
                      ("unified_only",sum(direct[k]==g and split[k]!=g for k,g in GOLD.items())),
                      ("split_only",sum(split[k]==g and direct[k]!=g for k,g in GOLD.items()))):
        assert result[key]==count
        output[key]=count
    return output


if __name__=="__main__":
    print(json.dumps(audit(sys.stdin.buffer.read(1024*1024+1)),indent=2,sort_keys=True))
