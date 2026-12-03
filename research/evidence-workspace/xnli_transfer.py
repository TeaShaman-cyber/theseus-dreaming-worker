"""Noncommercial XNLI diagnostic: public archive contains hashes, not corpus text."""
from collections import Counter
from functools import partial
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
from urllib.request import Request, build_opener
from urllib.error import HTTPError
import zipfile

import nli_encoder as enc
from azure_translation import ENDPOINT
from clef_sufficiency import (MODELS, account, api, usage, evaluate_bound, request_bytes,
                              request_sha, NoRedirect, top)
from hindsight_sufficiency import metrics, policy, LEVELS
from pilot import strict_load

ZIP_SHA="4ba1d5e1afdb7161f0f23c66dc787802ccfa8a25a3ddd3b165a35e50df346ab1"
SEED="theseus-xnli-v1:"
ARMS=("ru","azure","en")
LABELS={"entailment":"S","contradiction":"C","neutral":"N"}
ROOT=Path(__file__).resolve().parent
ARCHIVE=ROOT.parent/"runs/20261201-xnli-transfer"

def select(rows,n=10):
    by={}
    for r in rows:
        lang=r["language"]
        if lang not in ("ru","en"):continue
        k=r["pairID"]
        if not isinstance(k,str) or not re.fullmatch(r"[0-9]+",k):
            raise ValueError("pair identity")
        group=by.setdefault(k,{})
        if lang in group:raise ValueError("duplicate language")
        group[lang]=r
    out=[]
    counts=Counter()
    seen=set()
    for k in sorted(by,key=lambda k:enc.digest((SEED+k).encode())):
        g=by[k]
        if set(g)!={"ru","en"}:continue
        label=g["en"]["gold_label"]
        if label not in LABELS or label!=g["ru"]["gold_label"] or counts[label]>=n:continue
        c=dict(id=k,gold=LABELS[label],**{a:[g[a]["sentence1"],g[a]["sentence2"]] for a in ("ru","en")})
        if any(not isinstance(s,str) or not s.strip() or len(s)>600 for a in ("ru","en") for s in c[a]):continue
        identity=(label,c["ru"][0],c["en"][0])
        if identity in seen:continue
        seen.add(identity);counts[label]+=1;out.append(c)
    if counts!={k:n for k in LABELS}:raise ValueError("insufficient balanced pairs")
    return out

def load_zip(path):
    if enc.digest(path.read_bytes())!=ZIP_SHA:raise ValueError("dataset hash")
    with zipfile.ZipFile(path) as z, z.open("XNLI-1.0/xnli.test.jsonl") as f:
        return select(json.loads(l) for l in f)

def selection(cases):
    return dict(protocol="xnli-selection-v1",dataset_sha=ZIP_SHA,seed=SEED,
                cases=[dict(id=c["id"],gold=c["gold"],pairs={a:enc.digest(enc.wire(c[a])) for a in ("ru","en")}) for c in cases])

def cases_for(cases):
    return [dict(id=c["id"]+"/"+a,suite=a,gold=c["gold"],eligible=True,premise=c[a][0],hypothesis=c[a][1])
            for i,c in enumerate(cases) for a in ARMS[i%3:]+ARMS[:i%3]]

def comparison(cases,left,right):
    common=set(left)&set(right)
    a={c["id"] for c in cases if c["id"] in common and left[c["id"]]==c["gold"]}
    b={c["id"] for c in cases if c["id"] in common and right[c["id"]]==c["gold"]}
    return dict(observed=len(common),both_correct=len(a&b),improved=len(b-a),regressed=len(a-b),neither=len(common-(a|b)))

def scratch():
    p=Path.cwd().resolve();h=Path.home().resolve()
    if (p.parent!=h or not p.name.startswith(".dw166-xnli.") or p.stat().st_uid!=os.getuid()
        or stat.S_IMODE(p.stat().st_mode)!=0o700 or h.stat().st_uid!=os.getuid()
        or stat.S_IMODE(h.stat().st_mode)&0o022):
        raise ValueError("private scratch")
    return p

def clean_source():
    if subprocess.check_output(["git","-C",str(ROOT),"status","--porcelain"],text=True):raise ValueError("dirty checkout")
    return subprocess.check_output(["git","-C",str(ROOT),"rev-parse","HEAD"],text=True).strip()

def save(path,data):
    with path.open("xb") as f:f.write(enc.wire(data)+b"\n")

def choose():
    root=scratch()
    save(root/"selection.json",selection(load_zip(root/"xnli.zip")))

def translation_mapping(path,raw,texts,*,status=200):
    with path.open("xb") as f:f.write(raw)
    if status!=200 or len(raw)>65536:raise ValueError("translation transport")
    response=strict_load(raw)
    if type(response) is not list or len(response)!=len(texts):raise ValueError("translation cardinality")
    mapping={}
    for t,item in zip(texts,response):
        a=item["translations"]
        if len(a)!=1 or a[0]["to"]!="en" or not isinstance(a[0]["text"],str) or not a[0]["text"].strip() or len(a[0]["text"])>600:
            raise ValueError("translation shape")
        mapping[t]=a[0]["text"]
    return mapping


def translate():
    root=scratch();source=clean_source()
    cases=load_zip(root/"xnli.zip")
    frozen=(ARCHIVE/"selection.json").read_bytes()
    if enc.wire(selection(cases))+b"\n"!=frozen:raise ValueError("selection drift")
    texts=list(dict.fromkeys(t for c in cases for t in c["ru"]))
    if len(texts)>60 or sum(map(len,texts))>10000:raise ValueError("translation bound")
    token=subprocess.run([str(Path.home()/".local/bin/az-owner"),"account","get-access-token","--resource",
                          "https://cognitiveservices.azure.com/","--query","accessToken","-o","tsv"],
                         capture_output=True,text=True,timeout=60)
    if token.returncode or not token.stdout.strip():raise ValueError("token unavailable")
    body=enc.wire([{"Text":t} for t in texts])
    req=Request(ENDPOINT,data=body,headers={"Authorization":"Bearer "+token.stdout.strip(),
                                           "Content-Type":"application/json; charset=UTF-8"})
    with (root/"translation.pending").open("xb") as f:f.write(enc.digest(body).encode())
    start=time.perf_counter_ns()
    try:
        with build_opener(NoRedirect()).open(req,timeout=30) as resp:
            raw=resp.read(65537)
            status=resp.status
    except HTTPError as exc:
        raise RuntimeError("Azure HTTP "+str(exc.code)) from None
    elapsed=time.perf_counter_ns()-start
    mapping=translation_mapping(root/"translation-response.raw",raw,texts,status=status)
    for c in cases:c["azure"]=[mapping[t] for t in c["ru"]]
    save(root/"private-cases.json",cases)
    manifest=dict(protocol="xnli-translation-v1",source_sha=source,selection_sha=enc.digest(frozen),
        private_cases_sha=enc.digest((root/"private-cases.json").read_bytes()),
        request_sha=enc.digest(body),response_sha=enc.digest(raw),source_chars=sum(map(len,texts)),
        distinct_strings=len(texts),latency_ns=elapsed,
        variants=[dict(id=c["id"],arm=c["suite"],pair_sha=enc.pair_digest(c),
                       requests={m:request_sha(c,m) for m in MODELS},
                       equal=c["premise"]==c["hypothesis"]) for c in cases_for(cases)])
    save(root/"translation.json",manifest)
    print("translated",len(texts),"chars",manifest["source_chars"],"latency_ns",elapsed)

def frozen_cases():
    root=scratch()
    data=(root/"private-cases.json").read_bytes()
    manifest=strict_load((ARCHIVE/"translation.json").read_bytes())
    cases=strict_load(data)
    if enc.digest(data)!=manifest["private_cases_sha"] or selection(cases)!=strict_load((ARCHIVE/"selection.json").read_bytes()):
        raise ValueError("frozen input")
    variants=[dict(id=c["id"],arm=c["suite"],pair_sha=enc.pair_digest(c),requests={m:request_sha(c,m) for m in MODELS},
                   equal=c["premise"]==c["hypothesis"]) for c in cases_for(cases)]
    if variants!=manifest["variants"]:raise ValueError("variant hash")
    return cases_for(cases)

def read_rows(path):
    return [strict_load(l) for l in path.read_bytes().splitlines()] if path.exists() else []

def journal_response(pending, admitted, row, validate):
    """Retain unadmitted provider output privately, never in the export."""
    save(pending,row)
    validate(row)
    with admitted.open("ab") as f:f.write(enc.wire(row)+b"\n")
    pending.unlink()


def admit_clef(c,m,record):
    return admit_clef_bound(c["id"],m,request_sha(c,m),record)


def admit_clef_bound(case_id,m,expected_hash,record):
    row={k:v for k,v in record.items() if k not in ("source_sha","day")}
    relation,level=evaluate_bound(case_id,m,expected_hash,row)
    response=row['response']
    # Exact response envelope, without any unrecognized echoed text.
    if set(response)!={"success","errors","messages","result"} or response["messages"]!=[]:
        raise ValueError("response envelope")
    result=response["result"]
    if set(result)!={"model","answers","usage"} or set(result["usage"])!={"input_tokens","output_tokens"}:
        raise ValueError("response fields")
    a=result["answers"]
    if set(a["relation"])!={"type","choice","confidence","probabilities"} or set(a["sufficient"])!={"type","score","confidence","legend","probabilities"} or a["sufficient"]["legend"]!=dict(zip(("0","1","2"),LEVELS)):
        raise ValueError("answer fields")
    for key in ("relation","sufficient"):
        if type(a[key]["confidence"]) not in (int,float) or not 0<=a[key]["confidence"]<=1:raise ValueError("confidence range")
    if type(a["sufficient"]["score"]) not in (int,float) or not 0<=a["sufficient"]["score"]<=2:raise ValueError("score range")
    # Four-decimal provider rounding: score error <= .5e-4 and
    # weighted probability error <= (1+2)*.5e-4.
    score=a["sufficient"]["score"]
    probabilities=a["sufficient"]["probabilities"]
    if not math.isclose(score,sum(int(k)*v for k,v in probabilities.items()),
                        rel_tol=0,abs_tol=0.000200000001):
        raise ValueError("score expected value")
    return relation,level


def run_clef(count):
    root=scratch();source=clean_source();cases=frozen_cases()
    file=root/"clef.jsonl";pending=root/"clef.pending"
    raw_path=root/"clef-response.raw"
    if pending.exists() or pending.is_symlink() or file.is_symlink() or os.path.lexists(root/"clef-response.pending.json") or os.path.lexists(raw_path):raise ValueError("unreconciled attempt")
    identifier=account()
    sub=api("/accounts/"+identifier+"/subscriptions")
    if sub.get("success") is not True or sub.get("result")!=[]:raise ValueError("subscription state")
    before=usage(identifier)
    if before["neurons"]>5000:raise ValueError("free quota guard")
    order=[(c,m) for m in MODELS for c in cases]
    rows=read_rows(file)
    for (c,m),r in zip(order,rows):
        if r["source_sha"]!=source:raise ValueError("source changed")
        admit_clef(c,m,r)
        if r["day"]!=before["day"]:raise ValueError("quota day changed")
    if len(rows)>len(order):raise ValueError("row bound")
    for c,m in order[len(rows):len(rows)+count]:
        data=request_bytes(c,m)
        if len(data)>4096:raise ValueError("request bytes")
        with pending.open("xb") as f:f.write(enc.wire(dict(case=c["id"],model=m,request_sha=request_sha(c,m))))
        start=time.perf_counter_ns()
        response=api("/accounts/"+identifier+"/ai/run/@cf/cloudflare/"+m,data,response_path=raw_path)
        row=dict(case=c["id"],model=m,request_sha=request_sha(c,m),latency_ns=time.perf_counter_ns()-start,response=response)
        record=dict(row,source_sha=source,day=before["day"])
        journal_response(root/"clef-response.pending.json",file,record,partial(admit_clef,c,m))
        raw_path.unlink();pending.unlink();rows.append(row)
    print("observed",len(rows),"usage",usage(identifier))

def run_encoder():
    cases=frozen_cases()
    h=lambda:dict(enc.header(),protocol="xnli-encoder-v1",fixture_sha=enc.digest(enc.wire(cases)),max_calls=len(cases))
    score=partial(enc.score,cases=cases,suites=ARMS)
    verify=partial(enc.verify_protocol,cases=cases,protocol_header=h,summarize=score)
    enc.run_protocol(cases=cases,protocol_header=h,summarize=score,verifier=verify)
    raw=Path("receipt.jsonl").read_bytes()
    report=verify(raw)
    if report["status"]!="COMPLETE":raise ValueError("encoder incomplete")
    _,*rows,end=[strict_load(l) for l in raw.splitlines()]
    with Path("encoder.jsonl").open("xb") as f:
        for r in rows:
            f.write(enc.wire(dict(case=r["case"],pair_sha=r["pair_sha"],logits=r["logits"],tokens=len(r["ids"]),
                                  latency_ns=r["latency_ns"],source_sha=report["source_sha"]))+b"\n")
    save(Path("encoder-runtime.json"),dict(source_sha=report["source_sha"],model=enc.MODEL,revision=enc.REVISION,
         model_files=enc.FILES,requirements_sha=enc.REQUIREMENTS_SHA,init_ns=report["init_ns"],
         peak_rss_kib=report["peak_rss_kib"],private_receipt_sha=enc.digest(raw)))
    print("encoder",len(rows),"complete")

# The translation producer precedes the frozen inference source in Git.
# This archive verifier accepts only the recorded execution, not a later rerun.
EXECUTION_SOURCE="dc3dd62081ffea3fb3ce009fc2d80d41b6aee41b"
TRANSLATION_MANIFEST_SHA="4759e4e0983398207ce6d789e939eae4c4af15fd958782270864bc1951dd4107"

def summary(sel,manifest,clef,encoder):
    if enc.digest(enc.wire(manifest)+b"\n")!=TRANSLATION_MANIFEST_SHA:
        raise ValueError("translation manifest identity")
    if any(r.get("source_sha")!=EXECUTION_SOURCE for r in (*clef,*encoder)):
        raise ValueError("execution source identity")
    if enc.digest(enc.wire(sel)+b"\n")!=manifest["selection_sha"]:
        raise ValueError("selection identity")
    cases=sel["cases"]
    variants=manifest["variants"]
    # Preserve arm/case roster and bind every observation to frozen hashes.
    order=[(v,m) for m in MODELS for v in variants]
    if len(clef)>len(order) or len(encoder)>len(variants):raise ValueError("receipt length")
    by={m:{a:{} for a in ARMS} for m in (*MODELS,"deberta")}
    costs={m:{a:Counter() for a in ARMS} for m in by}
    rel={m:{a:{} for a in ARMS} for m in by}
    gold={c["id"]:c["gold"] for c in cases}
    for (v,m),r in zip(order,clef):
        if r.get("day")!="2026-12-01":raise ValueError("quota day identity")
        pred,level=admit_clef_bound(v["id"],m,v["requests"][m],r)
        u=r["response"]["result"]["usage"]
        k=v["id"].rsplit("/",1)[0];arm=v["arm"]
        rel[m][arm][k]=pred
        by[m][arm][k]=policy(pred,level)
        costs[m][arm].update(calls=1,input_tokens=u["input_tokens"],latency_ns=r["latency_ns"])
    for v,r in zip(variants,encoder):
        if (set(r)!={"case","pair_sha","logits","tokens","latency_ns","source_sha"}
            or r["case"]!=v["id"] or r["pair_sha"]!=v["pair_sha"]
            or type(r["tokens"]) is not int or not 5<=r["tokens"]<=enc.MAX_LENGTH
            or type(r["latency_ns"]) is not int or r["latency_ns"]<0):
            raise ValueError("encoder identity")
        k=v["id"].rsplit("/",1)[0];a=v["arm"]
        pred=enc.classify(r["logits"])
        rel["deberta"][a][k]=by["deberta"][a][k]=pred
        costs["deberta"][a].update(calls=1,input_tokens=r["tokens"],latency_ns=r["latency_ns"])
    out={}
    for m in by:
        expected=[dict(c,gold="DEFER" if c["gold"]=="N" else c["gold"]) for c in cases] if m in MODELS else cases
        expected_gold={c["id"]:c["gold"] for c in expected}
        out[m]={"arms":{},"paired":comparison(expected,by[m]["ru"],by[m]["azure"])}
        for a,p in by[m].items():
            out[m]["arms"][a]=dict(observed=len(p),correct=sum(v==expected_gold[k] for k,v in p.items()),
               relation_correct=sum(v==gold[k] for k,v in rel[m][a].items()),
               neutral_correct=sum(gold[k]=="N" and v==expected_gold[k] for k,v in p.items()),
               correct_decisive=sum(gold[k]!="N" and v==gold[k] for k,v in p.items()),
               false_decisive=sum(v in ("S","C") and v!=gold[k] for k,v in p.items()),
               decisive_deferred=sum(gold[k]!="N" and v in ("DEFER",None) for k,v in p.items()),
               costs=dict(costs[m][a]))
    return dict(status="COMPLETE" if len(clef)==len(order) and len(encoder)==len(variants) else "PARTIAL",models=out,
                deterministic_exact={a:sum(v["equal"] for v in variants if v["arm"]==a) for a in ARMS})

if __name__=="__main__":
    if sys.argv[1:]==["select"]:choose()
    elif sys.argv[1:]==["translate"]:translate()
    elif sys.argv[1:]==["encoder"]:run_encoder()
    elif len(sys.argv)==3 and sys.argv[1]=="clef" and sys.argv[2] in ("1","5","15","30"):run_clef(int(sys.argv[2]))
    elif sys.argv[1:]==["verify"]:
        s=summary(strict_load((ARCHIVE/"selection.json").read_bytes()),strict_load((ARCHIVE/"translation.json").read_bytes()),
                  read_rows(ARCHIVE/"clef.jsonl"),read_rows(ARCHIVE/"encoder.jsonl"))
        print(json.dumps(s,sort_keys=True,indent=2))
        raise SystemExit(0 if s["status"]=="COMPLETE" else 2)
    else:raise SystemExit("select, translate, clef 1|5|15|30, encoder or verify")
