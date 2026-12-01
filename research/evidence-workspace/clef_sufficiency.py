"""Bounded research-only Cloudflare joint-question comparison via existing proxy."""
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError

from hindsight_sufficiency import CASES, header as prior_header, request as prior_request, metrics, policy
from pilot import strict_load
from nli_encoder import wire

MODELS=("clef-flash","clef")
BASE="https://cloudflare.int.exe.xyz/client/v4"
MAX_TOKENS=1024
MAX_BYTES=65536
MAX_RECEIPT=1024*1024

def request(c,model):
    if model not in MODELS:
        raise ValueError("model")
    return dict(prior_request(c,"joint"),model=model)

def request_bytes(c,model):
    return json.dumps(request(c,model),ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()

def request_sha(c,model):
    return hashlib.sha256(request_bytes(c,model)).hexdigest()

def header():
    return dict(kind="header",protocol="clef-sufficiency-v1",fixture_sha=prior_header()["fixture_sha"],
                models=list(MODELS),route="workers-ai-rest-via-existing-exe-proxy",
                hosted_revision="UNKNOWN",max_calls=72,max_reported_input_tokens=MAX_TOKENS)

def top(probs,labels):
    if (type(probs) is not dict or set(probs)!=set(labels) or
        any(type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=1 for v in probs.values())
        or not math.isclose(sum(probs.values()),1,abs_tol=1e-5)):
        raise ValueError("probabilities")
    winners=[k for k in labels if probs[k]==max(probs.values())]
    return winners[0] if len(winners)==1 else None

def evaluate(c,model,row):
    return evaluate_bound(c["id"],model,request_sha(c,model),row)


def evaluate_bound(case_id,model,expected_request_sha,row):
    if (set(row)!={"case","model","request_sha","latency_ns","response"} or
        row["case"]!=case_id or row["model"]!=model or row["request_sha"]!=expected_request_sha or
        type(row["latency_ns"]) is not int or row["latency_ns"]<0):
        raise ValueError("row identity")
    envelope=row["response"]
    if envelope.get("success") is not True or envelope.get("errors")!=[]:
        raise ValueError("API envelope")
    result=envelope["result"]
    if result.get("model") not in (model,"@cf/cloudflare/"+model):
        raise ValueError("model identity")
    answers=result["answers"]
    if set(answers)!={"relation","sufficient"}:
        raise ValueError("question identity")
    a,b=answers["relation"],answers["sufficient"]
    if a["type"]!="choice" or b["type"]!="score":
        raise ValueError("answer type")
    rel=top(a["probabilities"],("S","C","N"))
    level=top(b["probabilities"],("0","1","2"))
    if a["choice"] not in ("S","C","N") or (rel is not None and a["choice"]!=rel):
        raise ValueError("choice mismatch")
    u=result["usage"]
    if (type(u["input_tokens"]) is not int or not 1<=u["input_tokens"]<=MAX_TOKENS
        or type(u["output_tokens"]) is not int or u["output_tokens"]!=0):
        raise ValueError("usage")
    return rel,int(level) if level is not None else None

def roster():
    return [(c,m) for m in MODELS for c in CASES]

def summarize(rows):
    order=roster()
    if type(rows) is not list or len(rows)>len(order):
        raise ValueError("row count")
    pairs={m:{} for m in MODELS}
    costs={m:dict(calls=0,input_tokens=0,latency_ns=0) for m in MODELS}
    for (c,m),r in zip(order,rows):
        pairs[m][c["id"]]=evaluate(c,m,r)
        costs[m]["calls"]+=1
        costs[m]["input_tokens"]+=r["response"]["result"]["usage"]["input_tokens"]
        costs[m]["latency_ns"]+=r["latency_ns"]
    return dict(models={m:metrics(CASES,pairs[m]) for m in MODELS},costs=costs,
        languages={l:{m:metrics([c for c in CASES if c["suite"]==l],pairs[m]) for m in MODELS} for l in ("en","ru")})

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None

def api(path,body=None,*,response_path=None):
    req=Request(BASE+path,data=body,headers={"Content-Type":"application/json"})
    try:
        with build_opener(NoRedirect()).open(req,timeout=25) as response:
            data=response.read(MAX_BYTES+1)
            if response_path is not None:
                with response_path.open("xb") as f:f.write(data)
            if response.status!=200 or len(data)>MAX_BYTES:
                raise ValueError("transport response bound")
            return strict_load(data)
    except HTTPError as exc:
        # Never print provider error bodies or URLs.
        raise RuntimeError("HTTP "+str(exc.code)) from None

def account():
    data=api("/accounts")
    if data.get("success") is not True or len(data["result"])!=1:
        raise ValueError("account ambiguity")
    identifier=data["result"][0]["id"]
    if not re.fullmatch("[0-9a-f]{32}",identifier):
        raise ValueError("account identity")
    return identifier

def usage(identifier):
    day=datetime.now(timezone.utc).date().isoformat()
    query=dict(query="query($a:string,$d:Date){viewer{accounts(filter:{accountTag:$a}){aiInferenceAdaptiveGroups(limit:100,filter:{date_geq:$d}){count sum{totalNeurons totalInputTokens totalOutputTokens}}}}}",
               variables=dict(a=identifier,d=day))
    r=api("/graphql",wire(query))
    if r.get("errors"):
        raise ValueError("analytics unavailable")
    accounts=r["data"]["viewer"]["accounts"]
    if len(accounts)!=1:
        raise ValueError("analytics scope")
    groups=accounts[0]["aiInferenceAdaptiveGroups"]
    return dict(day=day,neurons=sum(g["sum"]["totalNeurons"] for g in groups),
                calls=sum(g["count"] for g in groups))

def run(count):
    root=Path.cwd().resolve()
    home=Path.home().resolve()
    mode=root.stat()
    if (home.stat().st_uid!=os.getuid() or stat.S_IMODE(home.stat().st_mode)&0o022
        or root.parent!=home or not root.name.startswith(".dw166-clef-qa.")
        or mode.st_uid!=os.getuid() or stat.S_IMODE(mode.st_mode)!=0o700):
        raise ValueError("private scratch")
    file=root/"receipt.jsonl"
    pending=root/"attempt.pending"
    if pending.exists() or pending.is_symlink():
        raise ValueError("unreconciled attempt; no retries")
    if file.is_symlink():
        raise ValueError("receipt symlink")
    source=subprocess.check_output(["git","-C",str(Path(__file__).resolve().parent),"rev-parse","HEAD"],text=True).strip()
    if subprocess.check_output(["git","-C",str(Path(__file__).resolve().parent),"status","--porcelain"],text=True):
        raise ValueError("dirty research checkout")
    identifier=account()
    subscriptions=api("/accounts/"+identifier+"/subscriptions")
    if subscriptions.get("success") is not True or subscriptions.get("result")!=[]:
        raise ValueError("subscription state requires review")
    before=usage(identifier)
    # Reserve 2000 neurons for this entire 72-call experiment: at the
    # documented rates, even 1024 reported tokens per call is < 1000.
    # Analytics is delayed; this is a conservative guard, not a billing proof.
    if before["neurons"]>7000:
        raise ValueError("free allocation not safely available")
    if file.exists():
        h,*rows=[strict_load(line) for line in file.read_bytes().splitlines()]
        if verify(file.read_bytes())["source_sha"]!=source or h["before"]["day"]!=before["day"]:
            raise ValueError("execution identity changed")
        summarize(rows)
    else:
        rows=[]
        with file.open("xb") as f:
            f.write(wire(dict(**header(),source_sha=source,before=before))+b"\n")
    for c,m in roster()[len(rows):len(rows)+count]:
        data=request_bytes(c,m)
        if len(data)>4096:
            raise ValueError("request bytes")
        with pending.open("xb") as f:
            f.write(wire(dict(case=c["id"],model=m,request_sha=request_sha(c,m))))
        start=time.perf_counter_ns()
        response=api("/accounts/"+identifier+"/ai/run/@cf/cloudflare/"+m,data)
        row=dict(case=c["id"],model=m,request_sha=request_sha(c,m),latency_ns=time.perf_counter_ns()-start,response=response)
        # Journal before admission so malformed output stops rather than retries.
        with file.open("ab") as f:
            f.write(wire(row)+b"\n")
        evaluate(c,m,row)
        pending.unlink()
        rows.append(row)
    print(json.dumps(summarize(rows),sort_keys=True))
    print("usage_after",json.dumps(usage(identifier),sort_keys=True))

def verify(data):
    if len(data)>MAX_RECEIPT:
        raise ValueError("receipt bound")
    h,*rows=[strict_load(line) for line in data.splitlines()]
    source=h.pop("source_sha")
    before=h.pop("before")
    if wire(h)!=wire(header()) or not re.fullmatch("[0-9a-f]{40}",source):
        raise ValueError("header")
    return dict(status="COMPLETE" if len(rows)==len(roster()) else "PARTIAL",source_sha=source,before=before,result=summarize(rows))

if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="run" and sys.argv[2] in ("1","2","4","6"):
        run(int(sys.argv[2]))
    elif sys.argv[1:]==["verify"]:
        result=verify(sys.stdin.buffer.read(MAX_RECEIPT+1))
        print(json.dumps(result,sort_keys=True,indent=2))
        raise SystemExit(0 if result["status"]=="COMPLETE" else 2)
    else:
        raise SystemExit("run 1|2|4|6 (private scratch cwd) or verify")
