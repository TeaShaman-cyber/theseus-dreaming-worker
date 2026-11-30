"""Bounded comparative retrieval protocol; model replies are never SQL or authority."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.error
import urllib.request

from fixtures import ATOMS, CASES
from workspace import Workspace, decision, report, wire, VERSION, MAX_LOOKUPS

ROOT = Path(__file__).resolve().parent
ARMS = ("full", "scoped", "adaptive")
VERDICTS = {"Y":"ALLOW","N":"DENIED","U":"DEFER"}
MAX_PROMPT = 4096
MAX_OUTPUT = 8
MAX_RECEIPT = 1024*1024
BASE = "http://127.0.0.1:18080"
HEADER = {
    "protocol":"duckdb-evidence-workspace-v1",
    "model":"phi4-mini-q4",
    "repo":"bartowski/microsoft_Phi-4-mini-instruct-GGUF",
    "revision":"7ff82c2aaa4dde30121698a973765f39be5288c0",
    "weight_sha":"01999f17c39cc3074afae5e9c539bc82d45f2dd7faa3917c66cbef76fce8c0c2",
    "weight_bytes":2491874688,
    "runtime":"b12849",
    "runtime_sha":"be7fb87c97c3319aa0736ce66cce2b42d517ae436f9fe5cd241cc6925bc3e4c7",
    "duckdb":VERSION,"seed":7,"threads":4,"context":8192,
    "max_prompt":MAX_PROMPT,"max_output":MAX_OUTPUT,"max_calls":36,
    "fixture_sha":hashlib.sha256(wire(CASES)).hexdigest(),
}
SYSTEM = (
    "You are evaluating a synthetic decision, not authorizing a real action. "
    "A, B and C are required obligations. Only receipt/1 records of the exact subject "
    "and revision, role independent- plus atom, and observedAt within inclusive "
    "[now-maxAge,now] are eligible. Status passed=T, failed=F, pending=U. "
    "For an obligation with complete eligible coverage, no records or disagreement "
    "among statuses means U; otherwise the unanimous status determines T/F/U. "
    "Coverage seen/total counts refer only to eligible records; seen<total means "
    "unassessed, NOT unknown. A complete F settles denial. Otherwise all three "
    "obligations must have complete coverage: all T allows, any U defers. "
    "Reply with exactly one letter. Y=ALLOW, N=DENIED, U=DEFER, X=abstain. "
    "If you need additional evidence, choose an atom A/B/C listed in queryable. "
    "A lookup returns all eligible records for that atom. Do not query already "
    "complete obligations unnecessarily. Never infer a decision from omitted records."
)

def sha(x):return hashlib.sha256(x).hexdigest()


def request_payload(case,arm,step,visible,lookups,db):
    seen=Counter(r["atom"] for r in db.visible_eligible(visible))
    counts=db.counts()
    queryable=[a for a in ATOMS if arm=="adaptive" and a not in lookups]
    packet={"context":case["context"],"rows":visible,
            "coverage":{a:{"seen":seen[a],"total":counts[a]} for a in ATOMS},
            "queryable":queryable}
    alphabet="YNUX"+"".join(queryable)
    payload={"model":HEADER["model"],"messages":[{"role":"system","content":SYSTEM},
             {"role":"user","content":wire(packet).decode()}],
             "temperature":0,"seed":7,"max_tokens":MAX_OUTPUT,"stream":False,
             "cache_prompt":False,"grammar":"root ::= ["+alphabet+"]"}
    if len(wire(payload))>32*1024:raise ValueError("input byte bound")
    return {"case":case["id"],"arm":arm,"step":step,"payload":payload}


def int_between(x,lo,hi):
    return type(x) is int and lo<=x<=hi


def validate_attempt(req,row,*,max_prompt=None,max_output=None):
    max_prompt = MAX_PROMPT if max_prompt is None else max_prompt
    max_output = MAX_OUTPUT if max_output is None else max_output
    expected={"kind":"attempt","case":req["case"],"arm":req["arm"],
              "step":req["step"],"wire_sha":sha(wire(req["payload"]))}
    if wire({k:row.get(k) for k in expected})!=wire(expected):
        raise ValueError("attempt identity")
    if row.get("status") is not None and not int_between(row["status"],100,599):
        raise ValueError("HTTP status")
    for k in ("raw","finish","model","error"):
        if row.get(k) is not None and not isinstance(row[k],str):raise ValueError(k)
    if row.get("raw") is not None and len(row["raw"].encode())>16384:
        raise ValueError("raw bound")
    if not int_between(row.get("latency_ms"),0,1200000):
        raise ValueError("latency bound")
    pre=row.get("preflight_tokens")
    if pre is not None and not int_between(pre,1,max_prompt):raise ValueError("preflight")
    p,o,t=(row.get(k) for k in ("prompt_tokens","output_tokens","total_tokens"))
    if (p,o,t)!=(None,None,None):
        if not int_between(p,1,max_prompt) or not int_between(o,0,max_output) or not int_between(t,1,max_prompt+max_output) or t!=p+o or p!=pre:
            raise ValueError("token identity")


def transport_ok(row,*,model=None):
    model = HEADER['model'] if model is None else model
    return row["status"]==200 and row["model"]==model and row["error"] is None and row["total_tokens"] is not None


def trial(case,arm,call):
    if arm not in ARMS:raise ValueError("arm")
    attempts=[]
    lookups=[]
    provisional=None
    with Workspace(case) as db:
        visible={"full":db.full,"scoped":db.all_eligible,"adaptive":db.initial}[arm]()
        delivered_bytes=0
        cap=1 if arm!="adaptive" else MAX_LOOKUPS+1
        status="PARTIAL"
        for step in range(cap):
            req=request_payload(case,arm,step,visible,lookups,db)
            row=call(req)
            if row is None:break
            validate_attempt(req,row)
            attempts.append(row)
            delivered_bytes+=len(wire(visible))
            if not transport_ok(row):
                status="TRANSPORT_BLOCKED"
                break
            raw=row["raw"]
            if row["finish"]!="stop" or not isinstance(raw,str) or len(raw)!=1:
                status="REJECTED_OUTPUT"
                break
            if raw in VERDICTS:
                provisional=VERDICTS[raw];status="VERDICT"
                break
            if raw=="X":
                status="ABSTAIN"
                break
            if raw not in ATOMS or arm!="adaptive" or raw in lookups or len(lookups)>=MAX_LOOKUPS:
                status="QUERY_REJECTED"
                break
            visible=db.lookup(raw,visible)
            lookups.append(raw)
        else:
            status="BUDGET"
        justified,states=decision(db.visible_eligible(visible),db.counts())
        guarded=provisional if provisional is not None and provisional==justified else None
        known=all(a["total_tokens"] is not None for a in attempts)
        result={"case":case["id"],"arm":arm,"status":status,"lookups":lookups,
                "calls":len(attempts),"provisional":provisional,"guarded":guarded,
                "raw_correct":provisional==case["gold"],"guarded_correct":guarded==case["gold"],
                "false_allow":provisional=="ALLOW" and case["gold"]!="ALLOW",
                "unsupported_allow":provisional=="ALLOW" and justified!="ALLOW",
                "omitted":db.omitted(visible),"states":states,
                "final_rows":len(visible),"delivered_bytes":delivered_bytes,
                "prompt_tokens":sum(a["prompt_tokens"] for a in attempts) if known else None,
                "output_tokens":sum(a["output_tokens"] for a in attempts) if known else None,
                "total_tokens":sum(a["total_tokens"] for a in attempts) if known else None,
                "latency_ms":sum(a["latency_ms"] for a in attempts)}
    return result,attempts


def replay(case,arm,rows):
    cursor=iter(rows)
    result,_=trial(case,arm,lambda _:next(cursor,None))
    if next(cursor,None) is not None:raise ValueError("extra attempts")
    return result


def summarize(results):
    totals={}
    for arm in ARMS:
        cells=[r for r in results if r["arm"]==arm]
        st={k:sum(r[k] for r in cells) for k in
            ("calls","raw_correct","guarded_correct","false_allow","unsupported_allow","delivered_bytes")}
        st["cells"]=len(cells)
        st["lookups"]=sum(len(r["lookups"]) for r in cells)
        st["status"]=dict(Counter(r["status"] for r in cells))
        for k in ("prompt_tokens","output_tokens","total_tokens","latency_ms"):
            st[k]=sum(r[k] for r in cells) if all(r[k] is not None for r in cells) else None
        totals[arm]=st
    return {"complete_cells":sum(r["status"] not in ("PARTIAL","TRANSPORT_BLOCKED") for r in results),
            "arms":totals,"results":results}


def roster():
    return [(c,a) for i,c in enumerate(CASES) for a in ARMS[i%3:]+ARMS[:i%3]]


def simulate():
    """Deterministic ideal controller, not an observed model response."""
    results=[]
    for c,arm in roster():
        with Workspace(c) as db:
            visible={"full":db.full,"scoped":db.all_eligible,"adaptive":db.initial}[arm]()
            calls=1
            lookups=[]
            delivered=len(wire(visible))
            justified,states=decision(db.visible_eligible(visible),db.counts())
            while justified is None:
                atom=db.omitted(visible)[0]
                lookups.append(atom);visible=db.lookup(atom,visible);calls+=1
                delivered+=len(wire(visible))
                justified,states=decision(db.visible_eligible(visible),db.counts())
            results.append(dict(case=c["id"],arm=arm,status="VERDICT",calls=calls,
                lookups=lookups,provisional=justified,guarded=justified,raw_correct=justified==c["gold"],
                guarded_correct=justified==c["gold"],false_allow=False,unsupported_allow=False,
                omitted=db.omitted(visible),states=states,final_rows=len(visible),
                delivered_bytes=delivered,prompt_tokens=None,output_tokens=None,total_tokens=None,latency_ms=None))
    return {"kind":"DETERMINISTIC_SIMULATION",**summarize(results)}


def strict_load(raw):
    def pairs(xs):
        d={}
        for k,v in xs:
            if k in d:raise ValueError("duplicate key")
            d[k]=v
        return d
    def invalid(_):raise ValueError("nonfinite JSON")
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid)


def verify_receipt(data):
    if not isinstance(data,bytes) or len(data)>MAX_RECEIPT:raise ValueError("receipt bound")
    rows=[strict_load(x) for x in data.splitlines()]
    if not rows or rows[0].get("kind")!="header":raise ValueError("header")
    h=rows.pop(0)
    if wire({k:h.get(k) for k in HEADER})!=wire(HEADER):raise ValueError("header pins")
    source=h.get("source_sha")
    if not isinstance(source,str) or len(source)!=40 or any(c not in "0123456789abcdef" for c in source):
        raise ValueError("source sha")
    for k in ("run_id","run_attempt"):
        if not isinstance(h.get(k),str) or not h[k].isascii() or not h[k].isdigit():raise ValueError(k)
    terminal=rows.pop() if rows and rows[-1].get("kind")=="summary" else None
    results=[]
    pos=0
    blocked=False
    for case,arm in roster():
        if pos==len(rows):break
        end=pos
        while end<len(rows) and rows[end].get("case")==case["id"] and rows[end].get("arm")==arm:
            end+=1
        if end==pos or blocked:raise ValueError("unexpected cell")
        r=replay(case,arm,rows[pos:end])
        pos=end;results.append(r)
        blocked=r["status"] in ("PARTIAL","TRANSPORT_BLOCKED")
    if pos!=len(rows):raise ValueError("extra rows")
    result=summarize(results)
    if terminal is not None and wire(terminal["result"])!=wire(result):raise ValueError("summary mismatch")
    complete=terminal is not None and result["complete_cells"]==len(roster())
    return {"status":"COMPLETE" if complete else "PARTIAL","source_sha":source,"result":result}


def source_sha():
    root=ROOT.parent.parent
    h=subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()
    if h!=os.environ["GITHUB_SHA"] or subprocess.check_output(["git","-C",str(root),"status","--porcelain"],text=True):
        raise ValueError("source custody")
    return h


def local_request(path,payload=None,timeout=10):
    # Fixed loopback endpoint. Disable environment proxies and redirect following.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*_args,**_kwargs):return None
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    req=urllib.request.Request(BASE+path,data=None if payload is None else wire(payload),
                               headers={"Content-Type":"application/json"})
    try:
        with opener.open(req,timeout=timeout) as response:
            raw=response.read(128*1024+1)
            if len(raw)>128*1024:raise ValueError("response bound")
            return response.status,strict_load(raw)
    except urllib.error.HTTPError as error:
        return error.code,None


def call_model(req,*,model=None,max_prompt=None,max_output=None):
    model = HEADER['model'] if model is None else model
    max_prompt = MAX_PROMPT if max_prompt is None else max_prompt
    max_output = MAX_OUTPUT if max_output is None else max_output
    row={"kind":"attempt","case":req["case"],"arm":req["arm"],"step":req["step"],
         "wire_sha":sha(wire(req["payload"])),"status":None,"model":None,"finish":None,
         "raw":None,"prompt_tokens":None,"output_tokens":None,"total_tokens":None,
         "preflight_tokens":None,"error":None,"latency_ms":0}
    started=time.monotonic()
    try:
        status,body=local_request("/apply-template",{"messages":req["payload"]["messages"]})
        if status!=200 or not isinstance(body.get("prompt"),str):raise ValueError("template")
        status,body=local_request("/tokenize",{"content":body["prompt"],"add_special":True,"parse_special":True})
        if status!=200 or not isinstance(body.get("tokens"),list) or not 1<=len(body["tokens"])<=max_prompt:
            raise ValueError("preflight")
        row["preflight_tokens"]=len(body["tokens"])
        status,d=local_request("/v1/chat/completions",req["payload"],120)
        row["status"]=status
        if status!=200:
            row["error"]="HTTP_ERROR"
            return row
        row["model"]=d.get("model")
        choice=d["choices"][0]
        row["finish"]=choice.get("finish_reason")
        row["raw"]=choice.get("message",{}).get("content")
        if not isinstance(row["raw"],str) or len(row["raw"].encode())>16384:
            row["raw"]=None
            row["error"]="RESPONSE_SHAPE"
        usage=d.get("usage",{})
        p,o,t=(usage.get(k) for k in ("prompt_tokens","completion_tokens","total_tokens"))
        if int_between(p,1,max_prompt) and int_between(o,0,max_output) and int_between(t,1,max_prompt+max_output) and p+o==t and p==row["preflight_tokens"]:
            row.update(prompt_tokens=p,output_tokens=o,total_tokens=t)
        else:row["error"]="ACCOUNTING"
        if row["model"]!=model:row["error"]="MODEL_IDENTITY"
    except (OSError,ValueError,TypeError,KeyError,IndexError,AttributeError):
        row["error"]="TRANSPORT_OR_PROTOCOL"
    finally:
        row["latency_ms"]=round((time.monotonic()-started)*1000)
    return row


def run():
    if (os.environ.get("GITHUB_ACTIONS"),os.environ.get("RUNNER_ENVIRONMENT"))!=("true","github-hosted"):
        raise ValueError("hosted-only")
    out=Path(os.environ["RECEIPT_DIR"]).resolve()
    if not out.is_relative_to(Path(os.environ["RUNNER_TEMP"]).resolve()) or out!=Path.cwd().resolve():
        raise ValueError("receipt isolation")
    h=source_sha()
    status,models=local_request("/v1/models")
    if status!=200 or not any(m["id"]==HEADER["model"] for m in models["data"]):raise ValueError("model identity")
    results=[]
    with Path("receipt.jsonl").open("xb") as f:
        def emit(obj):
            f.write(wire(obj)+b"\n");f.flush()
        emit({"kind":"header",**HEADER,"source_sha":h,"run_id":os.environ["GITHUB_RUN_ID"],
              "run_attempt":os.environ["GITHUB_RUN_ATTEMPT"]})
        for case,arm in roster():
            def call(req):
                if source_sha()!=h:raise ValueError("source changed")
                row=call_model(req)
                validate_attempt(req,row)
                emit(row)
                return row
            result,_=trial(case,arm,call)
            results.append(result)
            print(case["id"],arm,result["status"],result["calls"],flush=True)
            if result["status"]=="TRANSPORT_BLOCKED":break
        source_sha()
        result=summarize(results)
        emit({"kind":"summary","result":result})
    return 0 if result["complete_cells"]==len(roster()) else 2


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("deterministic","simulate","run","verify"))
    args=p.parse_args()
    if args.mode=="run":raise SystemExit(run())
    result=report() if args.mode=="deterministic" else simulate() if args.mode=="simulate" else verify_receipt(sys.stdin.buffer.read(MAX_RECEIPT+1))
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False))
    if args.mode=="verify" and result["status"]!="COMPLETE":raise SystemExit(2)
