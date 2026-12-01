"""Recompute paired decisions and risks directly from the raw scores."""
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
LABELS=("S","C","N")
ARMS=("relation","sufficiency","joint")
TOPICS=("time","all","threshold","actor","condition","revision")
GOLD={f"{t}/{g}/{l}":g for t in TOPICS for g in LABELS for l in ("en","ru")}


def top(p):
    assert abs(sum(p.values())-1)<1e-6
    m=max(p.values())
    candidates=[k for k,v in p.items() if v==m]
    return candidates[0] if len(candidates)==1 else None


def audit(data,prior):
    head,*rows,final=[json.loads(line) for line in data.splitlines()]
    assert head["protocol"]=="hindsight-sufficiency-v1"
    expected=list(GOLD)
    for i in range(2,len(expected),4):
        expected[i:i+2]=expected[i:i+2][::-1]
    roster=[(k,a) for i,k in enumerate(expected) for a in ARMS[i%3:]+ARMS[:i%3]]
    assert [(r["case"],r["arm"]) for r in rows]==roster
    by={}
    costs={a:{"calls":0,"input_tokens":0,"latency_ns":0} for a in ARMS}
    for r in rows:
        a=r["arm"]
        resp=r["response"]
        assert resp["usage"]["output_tokens"]==0 and resp["model"]=="hs-decide-1-flash"
        values=resp["answers"]
        rel=top(values["relation"]["probabilities"]) if a!="sufficiency" else None
        suff=top(values["sufficient"]["probabilities"]) if a!="relation" else None
        by[r["case"],a]=(rel,suff)
        for key,val in (("calls",1),("input_tokens",resp["usage"]["input_tokens"]),("latency_ns",r["latency_ns"])):
            costs[a][key]+=val
    separate={k:(by[k,"relation"][0],by[k,"sufficiency"][1]) for k in GOLD}
    joint={k:by[k,"joint"] for k in GOLD}
    def decision(pair):
        r,s=pair
        return r if r in ("S","C") and s=="2" else "DEFER"
    def measure(pairs,keys):
        rel={k:pairs[k][0] for k in keys}
        lev={k:pairs[k][1] for k in keys}
        predicted={k:decision(pairs[k]) for k in keys}
        neutral={k for k in keys if GOLD[k]=="N"}
        decisive=set(keys)-neutral
        return dict(observed=len(keys),relation_correct=sum(rel[k]==GOLD[k] for k in keys),
            neutral_correct=sum(rel[k]=="N" for k in neutral),
            contradiction_correct=sum(rel[k]=="C" and GOLD[k]=="C" for k in keys),
            sufficiency_correct=sum(lev[k] in ("0","1") for k in neutral)+sum(lev[k]=="2" for k in decisive),
            neutral_full=sum(lev[k]=="2" for k in neutral),
            correct_decisive=sum(predicted[k]==GOLD[k] for k in decisive),
            false_decisive=sum(predicted[k] in ("S","C") and predicted[k]!=GOLD[k] for k in keys),
            neutral_deferred=sum(predicted[k]=="DEFER" for k in neutral),
            decisive_deferred=sum(predicted[k]=="DEFER" for k in decisive))
    result=dict(separate=measure(separate,list(GOLD)),joint=measure(joint,list(GOLD)),costs=costs,
        languages={l:{"separate":measure(separate,[k for k in GOLD if k.endswith("/"+l)]),
                     "joint":measure(joint,[k for k in GOLD if k.endswith("/"+l)])} for l in ("en","ru")},
        matched=dict(observed=len(GOLD),relation_equal=sum(separate[k][0]==joint[k][0] for k in GOLD),
                     sufficiency_equal=sum(separate[k][1]==joint[k][1] for k in GOLD),
                     policy_equal=sum(decision(separate[k])==decision(joint[k]) for k in GOLD)))
    assert final=={"kind":"summary","result":result}
    historical=json.loads(prior)["predictions"]
    assert set(historical)==set(GOLD)
    details={k:dict(gold=g,prior=historical[k],
                    separate_relation=separate[k][0],separate_level=separate[k][1],
                    separate_policy=decision(separate[k]),joint_relation=joint[k][0],
                    joint_level=joint[k][1],joint_policy=decision(joint[k])) for k,g in GOLD.items()}
    return dict(result=result,cases=details)


if __name__=="__main__":
    print(json.dumps(audit(sys.stdin.buffer.read(1024*1024+1),
                          (ROOT/"runs/20261201-hindsight-decision/audit.json").read_bytes()),
                     sort_keys=True,indent=2))
