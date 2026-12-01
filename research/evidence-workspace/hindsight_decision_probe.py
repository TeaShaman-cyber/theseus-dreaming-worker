"""One bounded CPU decision-model comparison; no source or acceptance authority."""
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

from bilingual_nli import CASES, FIXTURE_SHA
from pilot import strict_load
from nli_encoder import wire, digest

REVISION="75ac8fbc27d29b4a10a0dedc84ccfce9e71cc7f7"
MODEL="hs-decide-1-flash"
WEIGHT_SHA="ce12180edeec1a17b97f874f95d58e49cc04e7a113bc38e573f8802a467dee56"
TOKENIZER_SHA="5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42"
LABELS=("S","C","N")
OPTIONS={
    "S":"The evidence establishes the claim.",
    "C":"The evidence establishes the negation of the claim.",
    "N":"The evidence establishes neither the claim nor its negation.",
}
MAX_TOKENS=1024
MAX_RECEIPT=1024*1024


def header():
    if digest(wire(CASES))!=FIXTURE_SHA:
        raise ValueError("fixture identity")
    return dict(kind="header",protocol="hindsight-decision-v1",model=MODEL,revision=REVISION,
                weight_sha=WEIGHT_SHA,tokenizer_sha=TOKENIZER_SHA,fixture_sha=FIXTURE_SHA,
                threads=4,dtype="float32",max_tokens=MAX_TOKENS,max_calls=36)


def request(c):
    return dict(model=MODEL,state=dict(evidence=c["premise"],claim=c["hypothesis"]),
                questions={"relation":dict(type="choice",
                    instructions="Assume the evidence is true. Which relation holds between the evidence and the claim? Use only these two texts.",
                    criteria=dict(OPTIONS))})


def request_sha(c):
    # Preserve option order as well as exact UTF-8 request content.
    return hashlib.sha256(json.dumps(request(c),ensure_ascii=False,separators=(",",":")).encode()).hexdigest()


def number(x):
    return type(x) in (int,float) and math.isfinite(x) and 0<=x<=1


def prediction(response):
    if set(response)!={"model","answers","usage"} or response["model"]!=MODEL:
        raise ValueError("response identity")
    usage=response["usage"]
    if (set(usage)!={"input_tokens","output_tokens"} or type(usage["input_tokens"]) is not int
            or not 1<=usage["input_tokens"]<=MAX_TOKENS
            or type(usage["output_tokens"]) is not int or usage["output_tokens"]!=0):
        raise ValueError("usage")
    if set(response["answers"])!={"relation"}:
        raise ValueError("question identity")
    a=response["answers"]["relation"]
    if set(a)!={"type","choice","confidence","probabilities"} or a["type"]!="choice":
        raise ValueError("answer shape")
    p=a["probabilities"]
    if set(p)!=set(LABELS) or not all(number(v) for v in p.values()) or not math.isclose(sum(p.values()),1,abs_tol=1e-6):
        raise ValueError("probabilities")
    best=max(p.values())
    winners=[k for k in LABELS if p[k]==best]
    if a["choice"] not in winners or not number(a["confidence"]):
        raise ValueError("choice")
    if not math.isclose(a["confidence"],max(0,(3*best-1)/2),abs_tol=1e-6):
        raise ValueError("confidence")
    return winners[0] if len(winners)==1 else None


def summarize(rows):
    if type(rows) is not list or len(rows)>len(CASES):
        raise ValueError("row bound")
    preds={}
    for c,r in zip(CASES,rows):
        if (set(r)!={"case","request_sha","latency_ns","response"} or r["case"]!=c["id"]
                or r["request_sha"]!=request_sha(c) or type(r["latency_ns"]) is not int or r["latency_ns"]<0):
            raise ValueError("row identity")
        preds[c["id"]]=prediction(r["response"])
    result={}
    for lang in ("all","en","ru"):
        selected=[c for c in CASES if lang=="all" or c["suite"]==lang]
        observed=[r for r in rows if lang=="all" or r["case"].endswith("/"+lang)]
        counts=Counter((c["gold"],preds.get(c["id"]) or "X") for c in selected)
        result[lang]=dict(cases=len(selected),observed=len(observed),
            correct=sum(counts[g,g] for g in LABELS),neutral_correct=counts["N","N"],
            contradiction_recall_count=counts["C","C"],false_nonneutral=counts["N","S"]+counts["N","C"],
            unresolved=sum(counts[g,"X"] for g in LABELS),
            confusion={g:{p:counts[g,p] for p in (*LABELS,"X")} for g in LABELS},
            input_tokens=sum(r["response"]["usage"]["input_tokens"] for r in observed),
            latency_ns=sum(r["latency_ns"] for r in observed))
    pairs=[(preds[a["id"]],preds[b["id"]],a["gold"]) for a,b in zip(CASES[::2],CASES[1::2])
           if a["id"] in preds and b["id"] in preds]
    result["paired"]=dict(observed=len(pairs),agree=sum(a is not None and a==b for a,b,g in pairs),
                          both_correct=sum(a==b==g for a,b,g in pairs),
                          both_wrong_agree=sum(a is not None and a==b!=g for a,b,g in pairs))
    return result


def verify_receipt(data, *, protocol_header, summarize, expected_rows):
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
            or any(c not in "0123456789abcdef" for c in source)
            or type(init) is not int or init<0):
        raise ValueError("header")
    final=rows.pop() if rows and rows[-1].get("kind")=="summary" else None
    result=summarize(rows)
    if final is not None and wire(final)!=wire(dict(kind="summary",result=result)):
        raise ValueError("summary")
    return dict(status="COMPLETE" if final and len(rows)==expected_rows else "PARTIAL",
                source_sha=source,init_ns=init,result=result)


def verify(data):
    return verify_receipt(data,protocol_header=header,summarize=summarize,expected_rows=len(CASES))

def run():
    if (os.environ.get("GITHUB_ACTIONS"),os.environ.get("RUNNER_ENVIRONMENT"))!=("true","github-hosted"):
        raise ValueError("hosted-only")
    import torch
    from hindsight_decision import DecisionModel
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    t=time.perf_counter_ns()
    model=DecisionModel.from_pretrained("model",device="cpu",dtype="float32",max_request_tokens=MAX_TOKENS)
    init=time.perf_counter_ns()-t
    h=dict(**header(),source_sha=os.environ["GITHUB_SHA"],run_id=os.environ["GITHUB_RUN_ID"],
           run_attempt=os.environ["GITHUB_RUN_ATTEMPT"],init_ns=init)
    rows=[]
    with Path("receipt.jsonl").open("xb") as f:
        f.write(wire(h)+b"\n")
        f.flush()
        for c in CASES:
            t=time.perf_counter_ns()
            response=model.answer(request(c))
            row=dict(case=c["id"],request_sha=request_sha(c),response=response,
                     latency_ns=time.perf_counter_ns()-t)
            # Retain malformed responses before validation; the verifier rejects them.
            f.write(wire(row)+b"\n")
            f.flush()
            prediction(response)
            rows.append(row)
            print(c["id"],response["answers"]["relation"]["choice"],flush=True)
        f.write(wire(dict(kind="summary",result=summarize(rows)))+b"\n")


def cli(run,verify):
    if sys.argv[1:]==["run"]:
        run()
    elif sys.argv[1:]==["verify"]:
        r=verify(sys.stdin.buffer.read(MAX_RECEIPT+1))
        print(json.dumps(r,indent=2,sort_keys=True))
        raise SystemExit(0 if r["status"]=="COMPLETE" else 2)
    else:
        raise SystemExit("run or verify")


if __name__=="__main__":
    cli(run,verify)
