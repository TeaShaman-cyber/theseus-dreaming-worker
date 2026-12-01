"""Research diagnostic: upstream-style sufficiency Score versus batched judgments."""
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

from hindsight_decision_probe import (CASES, MODEL, MAX_TOKENS, MAX_RECEIPT,
    header as prior_header, request as prior_request, prediction, number, wire)
from pilot import strict_load

ARMS=("relation","sufficiency","joint")
LEVELS=("The evidence does not answer the question",
        "The evidence answers part of the question; something it asks is missing",
        "The evidence fully answers the question")
INSTRUCTIONS="Does the evidence above answer the question? Judge only what the evidence states, not what could be guessed from it."
UPSTREAM="2b59d116d3905182fe575d5ec9aaa2fbf216a520"


def header():
    return dict(prior_header(),protocol="hindsight-sufficiency-v1",max_calls=108,upstream=UPSTREAM)


def request(c,arm):
    state=f"Question: Is this claim true or false? {c['hypothesis']}\n\nEvidence:\n{c['premise']}"
    questions={}
    if arm in ("relation","joint"):
        questions["relation"]=prior_request(c)["questions"]["relation"]
    if arm in ("sufficiency","joint"):
        questions["sufficient"]=dict(type="score",instructions=INSTRUCTIONS,criteria=list(LEVELS))
    if arm not in ARMS:
        raise ValueError("arm")
    return dict(model=MODEL,state=state,questions=questions)


def request_sha(c,arm):
    return hashlib.sha256(json.dumps(request(c,arm),ensure_ascii=False,separators=(",",":")).encode()).hexdigest()


def roster():
    return [(c,a) for i,c in enumerate(CASES) for a in ARMS[i%3:]+ARMS[:i%3]]


def score_level(a):
    if (set(a)!={"type","score","confidence","legend","probabilities"} or a["type"]!="score"
        or a["legend"]!=dict(zip(("0","1","2"),LEVELS)) or not number(a["confidence"])):
        raise ValueError("score shape")
    p=a["probabilities"]
    if set(p)!={"0","1","2"} or not all(number(v) for v in p.values()) or not math.isclose(sum(p.values()),1,abs_tol=1e-6):
        raise ValueError("score probabilities")
    s=a["score"]
    if type(s) not in (int,float) or not math.isfinite(s) or not math.isclose(s,sum(int(k)*v for k,v in p.items()),abs_tol=1e-6):
        raise ValueError("score expected value")
    winners=[int(k) for k,v in p.items() if v==max(p.values())]
    return winners[0] if len(winners)==1 else None


def answers(c,arm,r):
    if (set(r)!={"case","arm","request_sha","latency_ns","response"} or r["case"]!=c["id"]
        or r["arm"]!=arm or r["request_sha"]!=request_sha(c,arm)
        or type(r["latency_ns"]) is not int or r["latency_ns"]<0):
        raise ValueError("row identity")
    resp=r["response"]
    if set(resp)!={"model","answers","usage"} or resp["model"]!=MODEL or set(resp["answers"])!=set(request(c,arm)["questions"]):
        raise ValueError("response identity")
    u=resp["usage"]
    if set(u)!={"input_tokens","output_tokens"} or type(u["input_tokens"]) is not int or not 1<=u["input_tokens"]<=MAX_TOKENS or type(u["output_tokens"]) is not int or u["output_tokens"]!=0:
        raise ValueError("usage")
    relation=prediction(dict(resp,answers={"relation":resp["answers"]["relation"]})) if arm!="sufficiency" else None
    level=score_level(resp["answers"]["sufficient"]) if arm!="relation" else None
    return relation,level


def policy(relation,level):
    return relation if level==2 and relation in ("S","C") else "DEFER"


def metrics(cases,pairs):
    counts=Counter()
    for c in cases:
        k=c["id"]
        if k not in pairs:
            continue
        rel,level=pairs[k]
        g=c["gold"]
        out=policy(rel,level)
        counts["observed"]+=1
        counts["relation_correct"]+=rel==g
        counts["neutral_correct"]+=g=="N" and rel=="N"
        counts["contradiction_correct"]+=g=="C" and rel=="C"
        counts["sufficiency_correct"]+=level is not None and (level==2)==(g!="N")
        counts["neutral_full"]+=g=="N" and level==2
        counts["correct_decisive"]+=out==g and g!="N"
        counts["false_decisive"]+=out in ("S","C") and out!=g
        counts["neutral_deferred"]+=g=="N" and out=="DEFER"
        counts["decisive_deferred"]+=g!="N" and out=="DEFER"
    return {k:counts[k] for k in ("observed","relation_correct","neutral_correct","contradiction_correct","sufficiency_correct","neutral_full","correct_decisive","false_decisive","neutral_deferred","decisive_deferred")}


def summarize(rows):
    order=roster()
    if type(rows) is not list or len(rows)>len(order):
        raise ValueError("row bound")
    by={}
    costs={a:dict(calls=0,input_tokens=0,latency_ns=0) for a in ARMS}
    for (c,a),r in zip(order,rows):
        by[c["id"],a]=answers(c,a,r)
        costs[a]["calls"]+=1
        costs[a]["input_tokens"]+=r["response"]["usage"]["input_tokens"]
        costs[a]["latency_ns"]+=r["latency_ns"]
    separate={c["id"]:(by[c["id"],"relation"][0],by[c["id"],"sufficiency"][1]) for c in CASES
              if all((c["id"],a) in by for a in ARMS[:2])}
    joint={c["id"]:by[c["id"],"joint"] for c in CASES if (c["id"],"joint") in by}
    common=set(separate)&set(joint)
    return dict(separate=metrics(CASES,separate),joint=metrics(CASES,joint),costs=costs,
        languages={l:{"separate":metrics([c for c in CASES if c["suite"]==l],separate),
                     "joint":metrics([c for c in CASES if c["suite"]==l],joint)} for l in ("en","ru")},
        matched=dict(observed=len(common),relation_equal=sum(separate[k][0]==joint[k][0] for k in common),
                     sufficiency_equal=sum(separate[k][1]==joint[k][1] for k in common),
                     policy_equal=sum(policy(*separate[k])==policy(*joint[k]) for k in common)))


def verify_protocol(data, *, protocol_header, order, summarize):
    if len(data)>MAX_RECEIPT:
        raise ValueError("receipt bound")
    h,*rows=[strict_load(line) for line in data.splitlines()]
    source=h.pop("source_sha",None)
    init=h.pop("init_ns",None)
    for k in ("run_id","run_attempt"):
        value=h.pop(k,None)
        if type(value) is not str or not value.isascii() or not value.isdigit():
            raise ValueError(k)
    if (wire(h)!=wire(protocol_header()) or type(source) is not str or len(source)!=40
        or any(c not in "0123456789abcdef" for c in source) or type(init) is not int or init<0):
        raise ValueError("header")
    final=rows.pop() if rows and rows[-1].get("kind")=="summary" else None
    result=summarize(rows)
    if final is not None and wire(final)!=wire(dict(kind="summary",result=result)):
        raise ValueError("summary")
    return dict(status="COMPLETE" if final and len(rows)==len(order()) else "PARTIAL",source_sha=source,init_ns=init,result=result)


def run_protocol(*, protocol_header, order, summarize):
    if (os.environ.get("GITHUB_ACTIONS"),os.environ.get("RUNNER_ENVIRONMENT"))!=("true","github-hosted"):
        raise ValueError("hosted-only")
    import torch
    from hindsight_decision import DecisionModel
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    t=time.perf_counter_ns()
    model=DecisionModel.from_pretrained("model",device="cpu",dtype="float32",max_request_tokens=MAX_TOKENS)
    h=dict(**protocol_header(),source_sha=os.environ["GITHUB_SHA"],run_id=os.environ["GITHUB_RUN_ID"],
           run_attempt=os.environ["GITHUB_RUN_ATTEMPT"],init_ns=time.perf_counter_ns()-t)
    rows=[]
    with Path("receipt.jsonl").open("xb") as f:
        f.write(wire(h)+b"\n")
        f.flush()
        for c,a in order():
            t=time.perf_counter_ns()
            response=model.answer(request(c,a))
            row=dict(case=c["id"],arm=a,request_sha=request_sha(c,a),response=response,latency_ns=time.perf_counter_ns()-t)
            f.write(wire(row)+b"\n")
            f.flush()
            answers(c,a,row)
            rows.append(row)
        f.write(wire(dict(kind="summary",result=summarize(rows)))+b"\n")


def verify(data):
    return verify_protocol(data,protocol_header=header,order=roster,summarize=summarize)


def run():
    run_protocol(protocol_header=header,order=roster,summarize=summarize)


if __name__=="__main__":
    if sys.argv[1:]==["run"]:
        run()
    elif sys.argv[1:]==["verify"]:
        r=verify(sys.stdin.buffer.read(MAX_RECEIPT+1))
        print(json.dumps(r,indent=2,sort_keys=True))
        raise SystemExit(0 if r["status"]=="COMPLETE" else 2)
    else:
        raise SystemExit("run or verify")
