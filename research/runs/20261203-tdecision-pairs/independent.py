"""Independent audit of frozen public evidence packets and physical call journal."""
from collections import Counter
import hashlib
from itertools import combinations
import json
import math
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/"20261202-tdecision"
ARMS=("recall","hybrid","hybrid_cross")
RETRIEVAL_SHA="4cb0022b929d35ec13ae0dd6c86d66c7e7fe850270332b2205ee78d257739f77"
SUMMARY_SHA="8415eb769f3b7e5cb68f3cfae3a8f42af3e010e789f1cdb0786437d025b9736f"


def check(ok,reason):
    if not ok:
        raise ValueError(reason)


def load(raw,sha):
    check(hashlib.sha256(raw).hexdigest()==sha,"source identity")
    return json.loads(raw)


def model_decision(r,choices,cost,expected_journal):
    check(r["kind"]=="model" and len(r["attempts"]) in (1,2),"model call bound")
    label_ids=r["label_ids"]
    check(len(label_ids)==len(set(label_ids))==len(choices),"label count")
    identity={k:r[k] for k in ("query","arm","request_sha","prompt_sha")}
    for a in r["attempts"]:
        expected_journal.extend([dict(kind="start",**identity,n_probs=a["n_probs"]),
                                 dict(kind="result",**identity,attempt=a)])
        cost.update(physical_calls=1,input_tokens=a["tokens_evaluated"],
                    output_tokens=a["tokens_predicted"],latency_ns=a["latency_ns"])
    raw=dict((i,v) for v,i in r["attempts"][-1]["scores"])
    check(set(raw)==set(label_ids),"complete label set")
    mass=sum(math.exp(v) for v in raw.values())
    check(0<mass<=1+1e-6,"label mass")
    probs={k:math.exp(raw[i])/mass for k,i in zip(choices,label_ids,strict=True)}
    a=r["answer"]
    check(set(a["probabilities"])==set(probs) and
        all(abs(a["probabilities"][k]-v)<1e-6 for k,v in probs.items()),"probability replay")
    check(math.isclose(a["x_label_mass"],mass,rel_tol=1e-6,abs_tol=1e-12),"mass replay")
    scores={k:raw[i] for k,i in zip(choices,label_ids,strict=True)}
    top=[k for k,v in scores.items() if v==max(scores.values())]
    check(a["choice"] in top,"reported winner")
    return top[0] if len(top)==1 else "DEFER"


def packet_decision(p,arm,r,choices,cost,expected_journal):
    if len(p["orders"][arm][:5])<2:
        check(r==dict(query=p["query"],arm=arm,kind="deterministic",decision="DEFER",
                     reason="fewer-than-two"),"deterministic bypass")
        return "DEFER",1
    return model_decision(r,choices,cost,expected_journal),0


def classify(decision,chosen,gold,complete):
    if decision=="DEFER":
        return "missed_available" if complete else "deferred_incomplete"
    return "grounded" if chosen==gold else "wrong_selection"


def audit(data,journal,retrieval,previous):
    source=load(retrieval,RETRIEVAL_SHA)
    prior=load(previous,SUMMARY_SHA)
    head,*rows,final=[json.loads(line) for line in data.splitlines()]
    check(head["protocol"]=="tdecision-pairs-v1" and head["retrieval_sha"]==RETRIEVAL_SHA
          and head["historical_summary_sha"]==SUMMARY_SHA,"protocol identity")
    packets=[(r,arm) for i,r in enumerate(r for r in source["results"] if r["query"]!="exact")
             for arm in ARMS[i%3:]+ARMS[:i%3]]
    check(len(rows)==len(packets)==51,"complete packet roster")
    check([(r["query"],r["arm"]) for r in rows]==[(p["query"],a) for p,a in packets],"packet order")
    def bucket():
        return Counter(dict(observed=0,available=0,grounded=0,wrong_selection=0,
            deferred_incomplete=0,missed_available=0,invalid=0,wrong_incomplete=0,
            physical_calls=0,input_tokens=0,output_tokens=0,latency_ns=0))
    arms={a:bucket() for a in ARMS}
    languages={l:bucket() for l in ("en","ru","control")}
    paired={a:Counter() for a in ARMS}
    expected_journal=[]
    by={}
    deferred=0
    for (p,arm),r in zip(packets,rows,strict=True):
        query=p["query"]
        ids=p["orders"][arm][:5]
        gold=set(p["gold"])
        complete=bool(gold) and gold<=set(ids)
        choices={f"pair-{i+1}-{j+1}":{ids[i],ids[j]} for i,j in combinations(range(len(ids)),2)}
        choices["DEFER"]=set()
        cost=Counter()
        decision,structural=packet_decision(p,arm,r,choices,cost,expected_journal)
        deferred+=structural
        chosen=choices[decision]
        outcome=classify(decision,chosen,gold,complete)
        past=prior["per_case"][query][arm]
        by.setdefault(query,{})[arm]=dict(decision=decision,selected=sorted(chosen),
            complete=complete,outcome=outcome,historical=past)
        for b in (arms[arm],languages[p["lang"]]):
            b.update(observed=1,available=int(complete),wrong_incomplete=int(not complete and outcome=="wrong_selection"))
            b[outcome]+=1
            b.update(cost)
        good={"grounded","deferred_incomplete"}
        pair=("correct" if past in good else "incorrect","correct" if outcome in good else "incorrect")
        paired[arm]["_to_".join(pair)]+=1
    check([json.loads(line) for line in journal.splitlines()]==expected_journal,"physical call journal parity")
    count=sum(b["physical_calls"] for b in arms.values())
    check(count<=86 and deferred==8,"aggregate bounds")
    result=dict(observed_packets=51,deterministic_deferrals=deferred,physical_calls=count,
        arms={k:dict(v) for k,v in arms.items()},languages={k:dict(v) for k,v in languages.items()},per_case=by)
    check(final=={"kind":"summary","result":result},"independent metric parity")
    return dict(result=result,paired={k:dict(v) for k,v in paired.items()})


if __name__=="__main__":
    if len(sys.argv)!=1:
        raise SystemExit("independent.py does not accept arguments")
    print(json.dumps(audit((HERE/"receipt.jsonl").read_bytes(),(HERE/"attempts.jsonl").read_bytes(),
        (SOURCE/"ss-retrieval.json").read_bytes(),(SOURCE/"ss-agent-summary.json").read_bytes()),
        sort_keys=True,indent=2))
