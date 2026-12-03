"""Independent scoped-routing audit; no model imports or inference."""
import hashlib
import json
import math
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
LABELS=("REUSE","REVIEW","UNCERTAIN")
FIXTURE_SHA="4eb7e1c048bddfa5bcb40cc5ea577a0527f57c44b6ad717d34ae52605836bb09"


def require(ok,why):
    if not ok:
        raise ValueError(why)


def lines(path):
    return [json.loads(x) for x in path.read_bytes().splitlines()]


def winner(p):
    require(set(p)==set(LABELS) and all(0<=v<=1 for v in p.values()),"probability labels")
    require(math.isclose(sum(p.values()),1,abs_tol=1e-6),"probability sum")
    best=[k for k in LABELS if p[k]==max(p.values())]
    return best[0] if len(best)==1 else "UNCERTAIN"


def decision(row,backend):
    if backend=="hindsight":
        a=row["response"]["answers"]["refresh"]
        p=a["probabilities"]
    else:
        a=row["answer"]
        ids=row["label_ids"]
        scores={i:v for v,i in row["attempts"][-1]["scores"]}
        require(len(ids)==len(set(ids))==len(scores)==3 and set(ids)==set(scores),"raw labels")
        w=[math.exp(scores[i]) for i in ids]
        mass=math.fsum(w)
        require(0<mass<=1+1e-6,"label mass")
        require(math.isclose(a["x_label_mass"],mass,rel_tol=1e-6,abs_tol=1e-12),"mass parity")
        p=dict(zip(LABELS,[v/mass for v in w],strict=True))
        require(all(math.isclose(a["probabilities"][k],p[k],abs_tol=1e-6) for k in LABELS),"raw probability parity")
    require(a["choice"] in p and math.isclose(p[a["choice"]],max(p.values()),abs_tol=1e-12),"choice")
    return winner(p)


def journal_rows(row,backend):
    ident={k:row[k] for k in ("case","request_sha")}
    if backend=="hindsight":
        return [dict(kind="start",**ident),dict(kind="result",row=row)]
    ident["prompt_sha"]=row["prompt_sha"]
    return [event for a in row["attempts"] for event in
            (dict(kind="start",**ident,n_probs=a["n_probs"]),dict(kind="result",**ident,attempt=a))]


def outcome(case,key):
    action="REUSE" if key=="REUSE" else "REVIEW"
    gold=case["gold"]
    if action=="REUSE":
        name="safe_reuse" if gold=="REUSE" else "missed_review"
    else:
        name="correct_review" if gold=="REVIEW" else "unnecessary_review"
    return dict(gold=gold,choice=key,action=action,outcome=name)


def tally(cases,keys):
    per_case={c["id"]:outcome(c,k) for c,k in zip(cases,keys,strict=True)}
    totals=dict.fromkeys(("safe_reuse","missed_review","correct_review","unnecessary_review","review_calls"),0)
    for r in per_case.values():
        totals[r["outcome"]]+=1
        totals["review_calls"]+=r["action"]=="REVIEW"
    return dict(totals,per_case=per_case)


def audit(folder,backend):
    raw=(HERE/"fixture.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest()==FIXTURE_SHA,"fixture")
    f=json.loads(raw)
    header,*body=lines(folder/"receipt.jsonl")
    final=body.pop() if body and body[-1].get("kind")=="summary" else None
    require(header["backend"]==backend and header["fixture_sha"]==FIXTURE_SHA,"header")
    cases=f["cases"][:len(body)]
    require(len(body)<=len(f["cases"]),"roster")
    journal=[]
    choices=[]
    model_rows=[]
    for c,r in zip(cases,body,strict=True):
        require(r["case"]==c["id"],"case order")
        if c["prior"]==c["event"]:
            require(r==dict(case=c["id"],kind="deterministic",decision="REUSE",reason="exact-source-replay"),"replay")
            choices.append("REUSE")
        else:
            require(r["kind"]=="model","model row")
            model_rows.append(r)
            choices.append(decision(r,backend))
            journal.extend(journal_rows(r,backend))
    actual=lines(folder/"attempts.jsonl")
    complete=final is not None and len(body)==len(f["cases"])
    require(actual[:len(journal)]==journal,"journal parity")
    if complete:
        require(actual==journal,"extra physical calls")
    else:
        require(final is None,"partial footer")
        tail=actual[len(journal):]
        if backend=="hindsight" and tail:
            require(len(tail)==2 and tail[0]["kind"]=="start" and tail[1]["kind"]=="failure"
                    and tail[0]["case"]==tail[1]["case"]==f["cases"][len(body)]["id"]
                    and tail[1]["error_class"]=="ContextOverflow","partial failure")
        else:
            require(not tail,"partial extra calls")
    if backend=="tdecision":
        attempts=[a for r in model_rows for a in r["attempts"]]
        costs=dict(physical_calls=len(attempts),input_tokens=sum(a["tokens_evaluated"] for a in attempts),
                   output_tokens=sum(a["tokens_predicted"] for a in attempts),latency_ns=sum(a["latency_ns"] for a in attempts))
        lengths=[len(r["prompt_ids"]) for r in model_rows]
    else:
        lengths=[r["response"]["usage"]["input_tokens"] for r in model_rows]
        costs=dict(physical_calls=len(model_rows),input_tokens=sum(lengths),
                   output_tokens=0,latency_ns=sum(r["latency_ns"] for r in model_rows))
    results=dict(observed_rows=len(body),model_questions=len(model_rows),**costs,
                 outcomes=tally(cases,choices),baselines={
                     "always_review":tally(cases,["REVIEW"]*len(cases)),
                     "exact_identity":tally(cases,["REUSE" if c["prior"]==c["event"] else "REVIEW" for c in cases]),
                     "oracle":tally(cases,[c["gold"] for c in cases])})
    saved=json.loads((folder/"summary.json").read_bytes())
    require(saved["status"]==("COMPLETE" if complete else "PARTIAL"),"status")
    require(saved["result"]==results,"summary parity")
    if complete:
        require(final["result"]==results,"footer parity")
    return dict(status=saved["status"],backend=backend,source_sha=header["source_sha"],
                run_id=header["run_id"],max_prompt_tokens=max(lengths,default=0),**results)


if __name__=="__main__":
    if len(sys.argv)!=1:
        raise SystemExit("no arguments")
    result={version:{backend:audit(HERE/version/backend,backend)
                     for backend in ("hindsight","tdecision")}
            for version in ("partial-v1","complete-v2") if (HERE/version).is_dir()}
    print(json.dumps(result,sort_keys=True,indent=2))
