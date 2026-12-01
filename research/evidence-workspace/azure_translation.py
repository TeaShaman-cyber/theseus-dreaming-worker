"""Research-only RU -> EN preprocessing control using the existing Azure F0."""
from collections import Counter
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time
from urllib.request import Request, build_opener
from urllib.error import HTTPError

from bilingual_nli import CASES, FIXTURE_SHA
from clef_sufficiency import (MODELS, account, api, usage, evaluate, request_bytes,
                              request_sha, NoRedirect)
from hindsight_sufficiency import metrics, policy
from pilot import strict_load
from nli_encoder import wire, digest

RUSSIAN=[c for c in CASES if c["suite"]=="ru"]
ENGLISH={c["id"].rsplit("/",1)[0]:c for c in CASES if c["suite"]=="en"}
ARMS=("ru","azure","en")
ROOT=Path(__file__).resolve().parent
ARCHIVE=ROOT.parent/"runs/20261201-azure-translation"
ENDPOINT="https://theseus-translator.cognitiveservices.azure.com/translator/text/v3.0/translate?api-version=3.0&from=ru&to=en"
MAX_RECEIPT=1024*1024


def source_texts():
    return list(dict.fromkeys(c[k] for c in RUSSIAN for k in ("premise","hypothesis")))


def translation_receipt(response,source,latency):
    texts=source_texts()
    return dict(protocol="azure-ru-en-v1",fixture_sha=FIXTURE_SHA,source_sha=source,
                from_lang="ru",to_lang="en",sku="F0",texts=texts,response=response,
                source_chars=sum(len(t) for t in texts),latency_ns=latency)


def verify_translation(r):
    if (type(r) is not dict or set(r)!=set(translation_receipt([], "", 0))
            or not re.fullmatch("[0-9a-f]{40}",r["source_sha"])
            or type(r["latency_ns"]) is not int or r["latency_ns"]<0):
        raise ValueError("translation header")
    if wire(r)!=wire(translation_receipt(r["response"],r["source_sha"],r["latency_ns"])):
        raise ValueError("translation identity")
    rows=r["response"]
    if type(rows) is not list or len(rows)!=len(source_texts()):
        raise ValueError("translation cardinality")
    for item in rows:
        t=item.get("translations")
        if type(t) is not list or len(t)!=1 or t[0].get("to")!="en":
            raise ValueError("translation language")
        v=t[0].get("text")
        if type(v) is not str or not v.strip() or len(v)>4096:
            raise ValueError("translation text")
    return r


def translations(r):
    verify_translation(r)
    return dict(zip(r["texts"],[x["translations"][0]["text"] for x in r["response"]]))


def variant(c,a,mapping):
    if a=="ru":
        return c
    if a=="azure":
        return dict(c,**{k:mapping[c[k]] for k in ("premise","hypothesis")})
    if a=="en":
        ref=ENGLISH[c["id"].rsplit("/",1)[0]]
        return dict(c,premise=ref["premise"],hypothesis=ref["hypothesis"])
    raise ValueError("arm")


def roster(r):
    mapping=translations(r)
    return [(variant(c,a,mapping),m,a) for m in MODELS for i,c in enumerate(RUSSIAN)
            for a in ARMS[i%3:]+ARMS[:i%3]]


def summarize(rows,r):
    order=roster(r)
    if type(rows) is not list or len(rows)>len(order):
        raise ValueError("row bound")
    values={m:{a:{} for a in ARMS} for m in MODELS}
    costs={m:{a:Counter() for a in ARMS} for m in MODELS}
    for (c,m,a),row in zip(order,rows):
        if row.get("arm")!=a:
            raise ValueError("arm identity")
        values[m][a][c["id"]]=evaluate(c,m,{k:v for k,v in row.items() if k!="arm"})
        costs[m][a].update(calls=1,input_tokens=row["response"]["result"]["usage"]["input_tokens"],
                          latency_ns=row["latency_ns"])
    out={}
    for m in MODELS:
        out[m]={}
        for left,right in (("ru","azure"),("azure","en"),("ru","en")):
            common=set(values[m][left])&set(values[m][right])
            counts=Counter()
            for c in RUSSIAN:
                k=c["id"]
                if k not in common:continue
                g="DEFER" if c["gold"]=="N" else c["gold"]
                p,q=(policy(*values[m][a][k]) for a in (left,right))
                counts["both_correct"]+=p==q==g
                counts["improved"]+=p!=g and q==g
                counts["regressed"]+=p==g and q!=g
                counts["neither"]+=p!=g and q!=g
            out[m][left+"_to_"+right]=dict(observed=len(common),**{k:counts[k] for k in
                ("both_correct","improved","regressed","neither")})
    return dict(models={m:{a:metrics(RUSSIAN,values[m][a]) for a in ARMS} for m in MODELS},
        costs={m:{a:{k:costs[m][a][k] for k in ("calls","input_tokens","latency_ns")} for a in ARMS} for m in MODELS},
        matched=out)


def header(r):
    return dict(kind="header",protocol="azure-translation-control-v1",fixture_sha=FIXTURE_SHA,
                translation_sha=digest(wire(r)),models=list(MODELS),arms=list(ARMS),
                hosted_revision="UNKNOWN",max_calls=108)


def verify(data,r):
    if len(data)>MAX_RECEIPT:raise ValueError("receipt bound")
    h,*rows=[strict_load(line) for line in data.splitlines()]
    source=h.pop("source_sha",None)
    before=h.pop("before",None)
    if wire(h)!=wire(header(r)) or not isinstance(source,str) or not re.fullmatch("[0-9a-f]{40}",source):
        raise ValueError("receipt identity")
    if (type(before) is not dict or set(before)!={"day","neurons","calls"}
            or not re.fullmatch(r"\d{4}-\d{2}-\d{2}",before["day"])
            or any(type(before[k]) not in (int,float) or before[k]<0 for k in ("neurons","calls"))):
        raise ValueError("quota identity")
    return dict(status="COMPLETE" if len(rows)==len(roster(r)) else "PARTIAL",source_sha=source,
                before=before,result=summarize(rows,r))


def scratch():
    root=Path.cwd().resolve()
    home=Path.home().resolve()
    if (root.parent!=home or not root.name.startswith(".dw166-translation.")
        or home.stat().st_uid!=os.getuid() or stat.S_IMODE(home.stat().st_mode)&0o022
        or root.stat().st_uid!=os.getuid() or stat.S_IMODE(root.stat().st_mode)!=0o700):
        raise ValueError("private scratch")
    return root


def source_sha():
    if subprocess.check_output(["git","-C",str(ROOT),"status","--porcelain"],text=True):
        raise ValueError("dirty research checkout")
    return subprocess.check_output(["git","-C",str(ROOT),"rev-parse","HEAD"],text=True).strip()


def translate():
    root=scratch()
    source=source_sha()
    texts=source_texts()
    if digest(wire(CASES))!=FIXTURE_SHA or len(texts)!=24 or sum(map(len,texts))>10000:
        raise ValueError("frozen translation input")
    wrapper=Path.home()/".local/bin/az-owner"
    token=subprocess.run([str(wrapper),"account","get-access-token","--resource",
        "https://cognitiveservices.azure.com/","--query","accessToken","-o","tsv"],
        capture_output=True,text=True,timeout=60)
    if token.returncode or not token.stdout.strip():
        raise ValueError("Azure token unavailable")
    req=Request(ENDPOINT,data=wire([{"Text":t} for t in texts]),headers={
        "Authorization":"Bearer "+token.stdout.strip(),"Content-Type":"application/json; charset=UTF-8"})
    with (root/"translation.pending").open("xb") as f:f.write(b"attempt started")
    start=time.perf_counter_ns()
    try:
        with build_opener(NoRedirect()).open(req,timeout=30) as resp:
            body=resp.read(65537)
            if resp.status!=200 or len(body)>65536:raise ValueError("translation transport")
    except HTTPError as exc:
        raise RuntimeError("Azure HTTP "+str(exc.code)) from None
    r=translation_receipt(strict_load(body),source,time.perf_counter_ns()-start)
    with (root/"translation.json").open("xb") as f:f.write(wire(r)+b"\n")
    verify_translation(r)
    print("translated",len(texts),"characters",r["source_chars"],"latency_ns",r["latency_ns"])


def run(r,count):
    root=scratch()
    source=source_sha()
    file=root/"receipt.jsonl"
    pending=root/"attempt.pending"
    if pending.exists() or pending.is_symlink() or file.is_symlink():
        raise ValueError("unreconciled attempt or symlink")
    identifier=account()
    subscriptions=api("/accounts/"+identifier+"/subscriptions")
    if subscriptions.get("success") is not True or subscriptions.get("result")!=[]:
        raise ValueError("subscription state requires review")
    before=usage(identifier)
    # 108 x 1024 tokens at the highest documented rate is under 2500 neurons.
    if before["neurons"]>6000:raise ValueError("free allocation not safely available")
    if file.exists():
        data=file.read_bytes()
        v=verify(data,r)
        if v["source_sha"]!=source or v["before"]["day"]!=before["day"]:
            raise ValueError("execution identity changed")
        _,*rows=[strict_load(line) for line in data.splitlines()]
    else:
        rows=[]
        with file.open("xb") as f:f.write(wire(dict(**header(r),source_sha=source,before=before))+b"\n")
    for c,m,a in roster(r)[len(rows):len(rows)+count]:
        data=request_bytes(c,m)
        if len(data)>4096:raise ValueError("request bytes")
        with pending.open("xb") as f:f.write(wire(dict(case=c["id"],model=m,arm=a,request_sha=request_sha(c,m))))
        start=time.perf_counter_ns()
        response=api("/accounts/"+identifier+"/ai/run/@cf/cloudflare/"+m,data)
        row=dict(case=c["id"],model=m,arm=a,request_sha=request_sha(c,m),latency_ns=time.perf_counter_ns()-start,response=response)
        with file.open("ab") as f:f.write(wire(row)+b"\n")
        evaluate(c,m,{k:v for k,v in row.items() if k!="arm"})
        pending.unlink()
        rows.append(row)
    print("observed",len(rows),"usage",json.dumps(usage(identifier),sort_keys=True))


if __name__=="__main__":
    if sys.argv[1:]==["translate"]:
        translate()
    else:
        r=verify_translation(strict_load((ARCHIVE/"translation.json").read_bytes()))
        if sys.argv[1:]==["verify"]:
            result=verify(sys.stdin.buffer.read(MAX_RECEIPT+1),r)
            print(json.dumps(result,indent=2,sort_keys=True))
            raise SystemExit(0 if result["status"]=="COMPLETE" else 2)
        elif len(sys.argv)==3 and sys.argv[1]=="run" and sys.argv[2] in ("1","17","18"):
            run(r,int(sys.argv[2]))
        else:
            raise SystemExit("translate, run 1|17|18, or verify")
