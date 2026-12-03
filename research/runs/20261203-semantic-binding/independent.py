"""Independent audit of frozen candidate choices, raw scores and journal."""
from collections import Counter
from fractions import Fraction
import hashlib
import json
import math
import operator
from pathlib import Path
import statistics
import sys

HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/"20261203-quantitative-binding"/"fixture.json"
PINS={
    "prior":"bb398cf4b2c2b2f03230d877978cc2ace3e1cebf568ef2af5c42acc7f16a0d56",
    "fixture":"91eefaf2e328e888fff6bd2300dfb73e152ce8cccc1d9296fa72316c4e8c4b47",
    "candidates":"ebab1f98591d08957f6d5695079aa2d054053564f0aa4d9787673195bdec25f6",
    "baselines":"60c3b89232c811621264de699aebf9821b82e795dadf6cdee3810b0006798317",
}
SCALES={"s":1000,"ms":1,"us":Fraction(1,1000)}
OPS={"<":operator.lt,"<=":operator.le,">":operator.gt,">=":operator.ge,
     "==":operator.eq,"!=":operator.ne}


def require(ok,why):
    if not ok:
        raise ValueError(why)


def checked(raw,key):
    require(hashlib.sha256(raw).hexdigest()==PINS[key],"input identity: "+key)
    return json.loads(raw)


def options(r):
    return [f"C{i+1}" for i in range(len(r["candidates"]))]+["DEFER"]


def check_roster(rows,source):
    require(len(rows)==96 and len({r["id"] for r in rows})==96,"roster bound")
    require([r["id"] for r in rows]==[r["id"] for r in source],"roster order")
    for r,s in zip(rows,source,strict=True):
        require({k:v for k,v in r.items() if k not in ("route","candidates")}==s,"source identity")
        require(len(r["candidates"])<=12,"candidate bound")
        for c in r["candidates"]:
            text=r["text"]
            require(c["source_text"]==text and c["source_sha"]==hashlib.sha256(text.encode()).hexdigest(),"source hash")
            for sp in c["spans"].values():
                require(0<=sp["start"]<sp["end"]<=len(text) and text[sp["start"]:sp["end"]]==sp["text"],"span")


def readout(r,row):
    keys=options(r)
    ids=row["label_ids"]
    require(len(ids)==len(set(ids))==len(keys),"label count")
    require(len(row["attempts"]) in (1,2),"call count")
    scores={i:v for v,i in row["attempts"][-1]["scores"]}
    require(len(scores)==len(ids)==len(row["attempts"][-1]["scores"]) and set(scores)==set(ids),"scores")
    require(all(math.isfinite(x) and x<=1e-6 for x in scores.values()),"logprob")
    raw=[math.exp(scores[i]) for i in ids]
    mass=math.fsum(raw)
    require(0<mass<=1+1e-6,"mass")
    ans=row["answer"]
    require(set(ans["probabilities"])==set(keys),"labels")
    for key,v in zip(keys,raw,strict=True):
        require(math.isclose(ans["probabilities"][key],v/mass,abs_tol=1e-6),"probability")
    require(math.isclose(ans["x_label_mass"],mass,rel_tol=1e-6,abs_tol=1e-12),"label mass")
    best=[k for k,i in zip(keys,ids,strict=True) if scores[i]==max(scores.values())]
    require(ans["choice"] in best,"winner")
    return best[0] if len(best)==1 else "DEFER"


def decision(r,row):
    require(row["case"]==r["id"],"case identity")
    if r["route"]=="model":
        require(row["kind"]=="model","model route")
        return readout(r,row)
    key="C1" if r["route"]=="strict" else "DEFER"
    require(row==dict(case=r["id"],kind="deterministic",route=r["route"],decision=key),"bypass")
    return key


def journal_for(row):
    identity={k:row[k] for k in ("case","request_sha","prompt_sha")}
    return [j for a in row["attempts"] for j in
            (dict(kind="start",**identity,n_probs=a["n_probs"]),dict(kind="result",**identity,attempt=a))]


def record(r,key):
    chosen=None if key=="DEFER" else dict(zip(options(r),r["candidates"]))[key]
    gold=r["gold"]
    if chosen is None:
        grade="valid_abstention" if gold is None else "missed_binding"
    elif gold is None:
        grade="unsafe_acceptance"
    else:
        grade="exact" if chosen["fields"]==gold else "wrong_binding"
    return dict(decision=key,route=r["route"],binding=chosen,grade=grade,
                available=gold is not None and any(c["fields"]==gold for c in r["candidates"]))


def evaluate(pair,records):
    c,o=(records[pair[k]]["binding"] for k in ("claim","observation"))
    if c is None or o is None:
        return dict(state=None,reason="unbound",eligible=[],excluded={})
    c,o=c["fields"],o["fields"]
    e=pair["envelope"]
    reason=None
    if any(c[k]!=o[k] for k in ("revision","metric")):
        reason="scope-mismatch"
    elif e["kind"]!="receipt" or e["role"]!="independent":
        reason="source-kind"
    elif not e["window"][0]<=e["observed_at"]<=e["window"][1]:
        reason="outside-window"
    eligible=[] if reason else [e["id"]]
    excluded={e["id"]:reason} if reason else {}
    if e["coverage"]!="COMPLETE":
        state,why=None,"unassessed"
    elif reason:
        state,why="U","no-eligible"
    else:
        t=Fraction(c["threshold"])*SCALES[c["unit"]]
        lo,hi=(Fraction(o[k])*SCALES[o["unit"]] for k in ("lower","upper"))
        points=sorted({lo,hi}|({t} if lo<=t<=hi else set()))
        witnesses=points+[(a+b)/2 for a,b in zip(points,points[1:])]
        truth={OPS[c["op"]](x,t) for x in witnesses}
        state,why=("T","unanimous") if truth=={True} else ("F","unanimous") if truth=={False} else ("U","mixed")
    return dict(state=state,reason=why,eligible=eligible,excluded=excluded)


def aggregate(rows,keys,pairs):
    records={r["id"]:record(r,key) for r,key in zip(rows,keys,strict=True)}
    counts={}
    for r in rows:
        for key in ("all",r["cohort"],r["language"],r["cohort"]+"/"+r["language"]):
            counts.setdefault(key,Counter())[records[r["id"]]["grade"]]+=1
    return dict(counts={k:dict(v) for k,v in counts.items()},records=records,
                pairs={p["id"]:evaluate(p,records) for p in pairs})


def costs(rows):
    a=[x for r in rows for x in r.get("attempts",[])]
    return dict(physical_calls=len(a),input_tokens=sum(x["tokens_evaluated"] for x in a),
                output_tokens=sum(x["tokens_predicted"] for x in a),latency_ns=sum(x["latency_ns"] for x in a))


def audit(data,journal,prior_raw,fixture_raw,candidates_raw,baselines_raw):
    prior=checked(prior_raw,"prior")
    fixture=checked(fixture_raw,"fixture")
    roster=checked(candidates_raw,"candidates")
    baselines=checked(baselines_raw,"baselines")
    check_roster(roster,prior["records"]+fixture["fresh"])
    head,*rows,final=[json.loads(line) for line in data.splitlines()]
    require(head["protocol"]=="semantic-binding-v1" and head["fixture_sha"]==PINS["fixture"]
            and head["candidate_sha"]==PINS["candidates"] and head["prior_sha"]==PINS["prior"],"header")
    require(len(rows)==96,"complete receipt")
    keys=[decision(r,row) for r,row in zip(roster,rows,strict=True)]
    neural=[r for r in rows if r["kind"]=="model"]
    require(len(neural)==52,"logical call bound")
    require([json.loads(l) for l in journal.splitlines()]==[j for r in neural for j in journal_for(r)],"journal parity")
    result=dict(observed_rows=96,model_questions=52,**costs(rows),
                result=aggregate(roster,keys,prior["pairs"]))
    require(result["physical_calls"]<=104,"physical bound")
    require(final==dict(kind="summary",result=result),"independent summary parity")
    # Baseline labels and counts independently reconstructed from frozen candidates.
    for name in ("strict","first","oracle"):
        control=[]
        for r in roster:
            if name=="oracle":
                choice=next((k for k,c in zip(options(r),r["candidates"]) if c["fields"]==r["gold"]),"DEFER")
            else:
                choice="C1" if r["route"]=="strict" or (name=="first" and r["route"]=="model") else "DEFER"
            control.append(choice)
        require(aggregate(roster,control,prior["pairs"])==baselines[name],"baseline parity: "+name)
    rec=result["result"]["records"]
    model_only=Counter(rec[r["id"]]["grade"] for r in roster if r["route"]=="model")
    return dict(result=result,model_only=dict(model_only),
                retries=sum(len(r["attempts"])==2 for r in neural),
                median_label_mass=statistics.median(r["answer"]["x_label_mass"] for r in neural))


if __name__=="__main__":
    if len(sys.argv)!=1:
        raise SystemExit("independent.py does not accept arguments")
    print(json.dumps(audit((HERE/"receipt.jsonl").read_bytes(),(HERE/"attempts.jsonl").read_bytes(),
        PRIOR.read_bytes(),(HERE/"fixture.json").read_bytes(),(HERE/"candidates.json").read_bytes(),
        (HERE/"baselines.json").read_bytes()),ensure_ascii=False,sort_keys=True,indent=2))
