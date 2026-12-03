"""Public-only matched refresh comparison, using the existing Clef transport."""
import hashlib
import json
from pathlib import Path
import re
import stat
import subprocess
import sys
import time

import clef_sufficiency as transport
import public_knowledge_refresh as refresh

MODELS=transport.MODELS
MAX_BYTES=4096
MAX_REPORTED_TOKENS=4096
MAX_CALLS=22


def roster():
    return [(c,m) for m in MODELS for c in refresh.roster() if not refresh.exact_replay(c)]


def request(c,model):
    if model not in MODELS:
        raise ValueError("model")
    return dict(refresh.request(c,"hindsight"),model=model)


def request_bytes(c,model):
    return json.dumps(request(c,model),ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()


def request_sha(c,model):
    return hashlib.sha256(request_bytes(c,model)).hexdigest()


def header():
    return dict(kind="header",protocol="clef-public-refresh-v1",fixture_sha=refresh.FIXTURE_SHA,
                models=list(MODELS),hosted_revision="UNKNOWN",max_calls=MAX_CALLS,
                max_request_bytes=MAX_BYTES,max_reported_tokens=MAX_REPORTED_TOKENS,
                harness_request_limit=None)


def validate(c,model,row):
    if (set(row)!={"case","model","request_sha","latency_ns","response"}
            or row["case"]!=c["id"] or row["model"]!=model
            or row["request_sha"]!=request_sha(c,model)
            or type(row["latency_ns"]) is not int or row["latency_ns"]<0):
        raise ValueError("row identity")
    envelope=row["response"]
    if envelope.get("success") is not True or envelope.get("errors")!=[]:
        raise ValueError("API envelope")
    result=envelope["result"]
    if result.get("model") not in (model,"@cf/cloudflare/"+model):
        raise ValueError("model identity")
    if set(result["answers"])!={"refresh"}:
        raise ValueError("question identity")
    a=result["answers"]["refresh"]
    if a["type"]!="choice" or a["choice"] not in refresh.LABELS:
        raise ValueError("choice")
    top=transport.top(a["probabilities"],refresh.LABELS)
    if top is not None and a["choice"]!=top:
        raise ValueError("choice mismatch")
    u=result["usage"]
    if (type(u["input_tokens"]) is not int or not 1<=u["input_tokens"]<=MAX_REPORTED_TOKENS
            or type(u["output_tokens"]) is not int or u["output_tokens"]!=0):
        raise ValueError("usage")
    return top or "UNCERTAIN"


def summarize(rows):
    order=roster()
    if type(rows) is not list or len(rows)>len(order) or len(order)!=MAX_CALLS:
        raise ValueError("roster bound")
    cases=refresh.roster()
    picks={m:{c["id"]:"REUSE" for c in cases if refresh.exact_replay(c)} for m in MODELS}
    costs={m:dict(calls=0,input_tokens=0,latency_ns=0) for m in MODELS}
    for (c,m),row in zip(order,rows):
        picks[m][c["id"]]=validate(c,m,row)
        costs[m]["calls"]+=1
        costs[m]["input_tokens"]+=row["response"]["result"]["usage"]["input_tokens"]
        costs[m]["latency_ns"]+=row["latency_ns"]
    return dict(models={m:dict(outcomes=refresh.metrics(
        [c for c in cases if c["id"] in picks[m]],
        [picks[m][c["id"]] for c in cases if c["id"] in picks[m]]),
        **costs[m]) for m in MODELS},observed_calls=len(rows),baselines=refresh.baselines(cases))


def preflight(identifier):
    s=transport.api("/accounts/"+identifier+"/subscriptions")
    if s.get("success") is not True or s.get("result")!=[]:
        raise ValueError("subscription state requires review")
    u=transport.usage(identifier)
    if u["neurons"]>7000:
        raise ValueError("free allocation not safely available")
    return u


def verify(data):
    if not data or len(data)>transport.MAX_RECEIPT:
        raise ValueError("receipt bound")
    h,*rows=[transport.strict_load(line) for line in data.splitlines()]
    source=h.pop("source_sha",None)
    before=h.pop("before",None)
    if h!=header() or not isinstance(source,str) or not re.fullmatch("[0-9a-f]{40}",source):
        raise ValueError("header")
    if (type(before) is not dict or set(before)!={"day","neurons","calls"}
            or not isinstance(before["day"],str)
            or not re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}",before["day"])
            or any(type(before[k]) is not int or before[k]<0 for k in ("neurons","calls"))):
        raise ValueError("usage identity")
    return dict(status="COMPLETE" if len(rows)==MAX_CALLS else "PARTIAL",
                source_sha=source,before=before,result=summarize(rows))


def check_scratch(root):
    import os
    pending=root/"attempt.pending"
    if pending.exists() or pending.is_symlink():
        raise ValueError("unreconciled attempt; no retries")
    home=Path.home().resolve()
    mode=root.stat()
    if (root.parent!=home or not root.name.startswith(".dw190-clef-refresh.")
            or home.stat().st_uid!=os.getuid() or stat.S_IMODE(home.stat().st_mode)&0o022
            or mode.st_uid!=os.getuid() or stat.S_IMODE(mode.st_mode)!=0o700):
        raise ValueError("private scratch")
    if (root/"receipt.jsonl").is_symlink():
        raise ValueError("receipt symlink")


def append(path,row):
    with path.open("ab") as f:
        f.write(transport.wire(row)+b"\n")
        f.flush()


def run(count):
    root=Path.cwd().resolve()
    check_scratch(root)
    file=root/"receipt.jsonl"
    pending=root/"attempt.pending"
    repo=Path(__file__).resolve().parent
    source=subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip()
    if subprocess.check_output(["git","-C",str(repo),"status","--porcelain"],text=True):
        raise ValueError("dirty research checkout")
    identifier=transport.account()
    before=preflight(identifier)
    rows=[]
    if file.exists():
        data=file.read_bytes()
        v=verify(data)
        if v["source_sha"]!=source or v["before"]["day"]!=before["day"]:
            raise ValueError("execution identity changed")
        rows=[transport.strict_load(line) for line in data.splitlines()[1:]]
    else:
        with file.open("xb") as f:
            f.write(transport.wire(dict(header(),source_sha=source,before=before))+b"\n")
    for c,m in roster()[len(rows):len(rows)+count]:
        data=request_bytes(c,m)
        if len(data)>MAX_BYTES:
            raise ValueError("request bytes")
        ident=dict(case=c["id"],model=m,request_sha=request_sha(c,m))
        with pending.open("xb") as f:
            f.write(transport.wire(ident))
        start=time.perf_counter_ns()
        response=transport.api("/accounts/"+identifier+"/ai/run/@cf/cloudflare/"+m,data)
        row=dict(ident,latency_ns=time.perf_counter_ns()-start,response=response)
        append(file,row)
        validate(c,m,row)
        pending.unlink()
        rows.append(row)
    result=verify(file.read_bytes())
    print(json.dumps(dict(status=result["status"],observed_calls=len(rows),
                          usage_after=transport.usage(identifier)),sort_keys=True))


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="run" and sys.argv[2] in ("1","2","4","6"):
        run(int(sys.argv[2]))
    elif sys.argv[1:]==["verify"]:
        result=verify(sys.stdin.buffer.read(transport.MAX_RECEIPT+1))
        print(json.dumps(result,sort_keys=True,indent=2))
        raise SystemExit(0 if result["status"]=="COMPLETE" else 2)
    else:
        raise SystemExit("run 1|2|4|6 (private scratch cwd) or verify")
