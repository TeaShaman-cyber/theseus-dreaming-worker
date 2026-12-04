"""Fresh public-record transfer diagnostic, unchanged Clef question."""
from collections import Counter
import hashlib
import json
import re
from pathlib import Path
import subprocess
import sys
import time

import clef_refresh as clef
import public_knowledge_refresh as old

ARCHIVE=Path(__file__).resolve().parents[1]/"runs/20261204-fresh-public-refresh"
SOURCES_SHA="aea242699a6514b0653910a2bb828456609b2981d531fc915f40878ab398be1a"
CASES_SHA="9bdbb66386121033f97ca93ca236ba97e5e0eddb698e042c2677386a1bcff53c"
FIXTURE_SHA=hashlib.sha256(("fresh-public-refresh-v1:"+SOURCES_SHA+":"+CASES_SHA).encode()).hexdigest()
MODEL="clef"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def frozen(name,sha):
    raw=(ARCHIVE/name).read_bytes()
    if digest(raw)!=sha:
        raise ValueError("fixture identity")
    return json.loads(raw)


def roster():
    sources=frozen("sources.json",SOURCES_SHA)
    cases=frozen("cases.json",CASES_SHA)
    for s in sources.values():
        text=s["text"]
        if (s["kind"]!="public-comment" or s["span"]!=[0,len(text)]
                or not 1<=len(text)<=1800
                or digest(text.encode())!=s["text_sha256"]
                or s["text_sha256"]!=s["body_sha256"]):
            raise ValueError("source custody")
    rows=[dict(c,prior_record=sources[c["prior"]],event_record=sources[c["event"]]) for c in cases]
    if (len(rows)!=12 or len({c["id"] for c in rows})!=12
            or sum(old.exact_replay(c) for c in rows)!=2
            or Counter(c["gold"] for c in rows)!=dict(REVIEW=7,REUSE=5)
            or any(c["prior_record"]["created_at"]>c["event_record"]["created_at"] for c in rows)):
        raise ValueError("roster")
    return rows


def residual():
    return [c for c in roster() if not old.exact_replay(c)]


def request_bytes(c):
    return clef.request_bytes(c,MODEL)


def plan():
    return dict(protocol="fresh-clef-transfer-v1",sources_sha=SOURCES_SHA,cases_sha=CASES_SHA,
        model=MODEL,hosted_revision="UNKNOWN",requests=[
            dict(case=c["id"],request_sha=digest(request_bytes(c))) for c in residual()])


def summarize(rows):
    order=residual()
    if type(rows) is not list or len(rows)>len(order):
        raise ValueError("row bound")
    picks={c["id"]:clef.validate(c,MODEL,r) for c,r in zip(order,rows)}
    observed=[c for c in roster() if old.exact_replay(c) or c["id"] in picks]
    choices=["REUSE" if old.exact_replay(c) else picks[c["id"]] for c in observed]
    return dict(status="COMPLETE" if len(rows)==len(order) else "PARTIAL",
        observed_calls=len(rows),outcomes=old.metrics(observed,choices),
        baselines=old.baselines(observed),
        input_tokens=sum(r["response"]["result"]["usage"]["input_tokens"] for r in rows),
        latency_ns=sum(r["latency_ns"] for r in rows))


def verify(data):
    if not data or len(data)>clef.transport.MAX_RECEIPT:
        raise ValueError("receipt bound")
    head,*rows=[clef.transport.strict_load(line) for line in data.splitlines()]
    if (type(head) is not dict or set(head)!={"plan","source_sha","before"}
            or head["plan"]!=plan() or not isinstance(head["source_sha"],str)
            or not re.fullmatch("[0-9a-f]{40}",head["source_sha"])):
        raise ValueError("plan or execution identity")
    before=head["before"]
    if (type(before) is not dict or set(before)!={"day","neurons","calls"}
            or not isinstance(before["day"],str)
            or not re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}",before["day"])
            or any(type(before[k]) is not int or before[k]<0 for k in ("neurons","calls"))):
        raise ValueError("usage identity")
    return dict(header=head,result=summarize(rows))


def run(count):
    root=Path.cwd().resolve()
    clef.check_scratch(root)
    file=root/"receipt.jsonl"
    pending=root/"attempt.pending"
    repo=Path(__file__).resolve().parent
    if subprocess.check_output(["git","-C",str(repo),"status","--porcelain"],text=True):
        raise ValueError("dirty research checkout")
    source=subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip()
    if json.loads((ARCHIVE/"plan.json").read_bytes())!=plan():
        raise ValueError("frozen request plan")
    identifier=clef.transport.account()
    before=clef.preflight(identifier)
    rows=[]
    if file.exists():
        verified=verify(file.read_bytes())
        if verified["header"]["source_sha"]!=source or verified["header"]["before"]["day"]!=before["day"]:
            raise ValueError("execution identity changed")
        rows=[clef.transport.strict_load(line) for line in file.read_bytes().splitlines()[1:]]
    else:
        with file.open("xb") as f:
            f.write(clef.transport.wire(dict(plan=plan(),source_sha=source,before=before))+b"\n")
    for c in residual()[len(rows):len(rows)+count]:
        data=request_bytes(c)
        if len(data)>clef.MAX_BYTES:
            raise ValueError("request bytes")
        ident=dict(case=c["id"],model=MODEL,request_sha=digest(data))
        with pending.open("xb") as f:
            f.write(clef.transport.wire(ident))
        start=time.perf_counter_ns()
        response=clef.transport.api("/accounts/"+identifier+"/ai/run/@cf/cloudflare/"+MODEL,data)
        row=dict(ident,latency_ns=time.perf_counter_ns()-start,response=response)
        clef.append(file,row)
        clef.validate(c,MODEL,row)
        pending.unlink()
        rows.append(row)
    result=verify(file.read_bytes())["result"]
    print(json.dumps(dict(status=result["status"],observed_calls=len(rows),
        usage_after=clef.transport.usage(identifier)),sort_keys=True))


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="run" and sys.argv[2] in ("1","2","4","6"):
        run(int(sys.argv[2]))
    elif sys.argv[1:]==["verify"]:
        print(json.dumps(verify(sys.stdin.buffer.read(clef.transport.MAX_RECEIPT+1)),sort_keys=True,indent=2))
    else:
        raise SystemExit("run 1|2|4|6 (private scratch cwd) or verify")
