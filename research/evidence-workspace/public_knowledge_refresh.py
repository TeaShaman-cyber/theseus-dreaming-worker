"""Research-only scoped public knowledge refresh (#190). No source suppression."""
from collections import Counter
import json
import math
import os
from pathlib import Path
import sys
import time

import hindsight_decision_probe as hs
import tdecision_probe as td
from tdecision_pairs import validate_choice

ARCHIVE=Path(__file__).resolve().parents[1]/"runs/20261203-public-knowledge-refresh"
FIXTURE_SHA="4eb7e1c048bddfa5bcb40cc5ea577a0527f57c44b6ad717d34ae52605836bb09"
BACKENDS=("tdecision","hindsight")
LEGACY_MAX_TOKENS=1024
MAX_TOKENS=1792
NATIVE_LIMITS={"hindsight":131072,"tdecision":2047}
LABELS=("REUSE","REVIEW","UNCERTAIN")
CRITERIA={
    "REUSE":"The incoming record adds no material evidence or change to this selected knowledge item; retain its previous analysis.",
    "REVIEW":"The incoming record adds material evidence, a correction, a changed status, or a new observation relevant to this selected knowledge item.",
    "UNCERTAIN":"The supplied records do not establish whether reanalysis of this selected knowledge item is necessary.",
}
INSTRUCTIONS=("Compare the prior record with the incoming record only for the selected knowledge item. "
              "A new independent run is new evidence even if it reports identical numbers. A recap of "
              "the same run is not a new measurement. Distinguish pending, merged, verified and deployed. "
              "Do not infer source truth, authority or facts outside these records. "
              "REUSE applies only to the selected item, never to deleting or ignoring the incoming event globally. "
              "If in doubt choose UNCERTAIN.")


def roster():
    raw=(ARCHIVE/"fixture.json").read_bytes()
    if td.digest(raw)!=FIXTURE_SHA:
        raise ValueError("fixture identity")
    f=json.loads(raw)
    if f["scope"]!="PUBLICATION_SAFE" or f["protocol"]!="public-knowledge-refresh-v1":
        raise ValueError("scope")
    sources=f["sources"]
    for s in sources.values():
        if td.digest(s["text"].encode())!=s["text_sha256"] or not 1<=len(s["text"])<=1800:
            raise ValueError("source text identity")
        if s["kind"]=="public-comment" and s["span"][1]-s["span"][0]!=len(s["text"]):
            raise ValueError("source span")
    rows=[dict(c,prior_record=sources[c["prior"]],event_record=sources[c["event"]]) for c in f["cases"]]
    if (len(rows)!=14 or len({c["id"] for c in rows})!=14
            or sum(exact_replay(c) for c in rows)!=3
            or Counter(c["gold"] for c in rows)!=dict(REVIEW=7,REUSE=7)):
        raise ValueError("roster")
    return rows


def exact_replay(c):
    return c["prior"]==c["event"] and c["prior_record"]==c["event_record"]


def route(choice):
    if choice not in LABELS:
        raise ValueError("choice")
    return "REUSE" if choice=="REUSE" else "REVIEW"


def model_name(backend):
    if backend=="tdecision":
        return td.MODEL
    if backend=="hindsight":
        return hs.MODEL
    raise ValueError("backend")


def public_record(s):
    return dict(kind=s["kind"],created_at=s["created_at"],text=s["text"])


def request(c,backend):
    if exact_replay(c):
        raise ValueError("exact replay")
    return dict(model=model_name(backend),state=dict(selected_knowledge=c["focus"],
        prior=public_record(c["prior_record"]),incoming=public_record(c["event_record"])),
        questions={"refresh":dict(type="choice",instructions=INSTRUCTIONS,criteria=CRITERIA)})


def request_sha(c,backend):
    return td.digest(json.dumps(request(c,backend),ensure_ascii=False,separators=(",",":")).encode())


def header(backend,*,max_tokens=MAX_TOKENS):
    if max_tokens==NATIVE_LIMITS.get(backend):
        return native_header(backend)
    if max_tokens not in (LEGACY_MAX_TOKENS,MAX_TOKENS):
        raise ValueError("protocol budget")
    version=1 if max_tokens==LEGACY_MAX_TOKENS else 2
    common=dict(kind="header",protocol=f"public-knowledge-refresh-v{version}",backend=backend,
        model=model_name(backend),fixture_sha=FIXTURE_SHA,scope="PUBLICATION_SAFE",
        max_rows=14,max_questions=11,max_tokens=max_tokens,threads=4)
    if backend=="tdecision":
        return dict(common,revision=td.REVISION,weight_sha=td.WEIGHT_SHA,
            adapter_sha=td.ADAPTER_SHA,runtime=td.RUNTIME,quantization="Q8_0",
            max_physical_calls=22,cache_prompt=False,single_microbatch=True)
    return dict(common,revision=hs.REVISION,weight_sha=hs.WEIGHT_SHA,
        tokenizer_sha=hs.TOKENIZER_SHA,dtype="float32",max_physical_calls=11)


def native_header(backend):
    h=header(backend,max_tokens=MAX_TOKENS)
    return dict(h,protocol="public-knowledge-refresh-v3",
                max_tokens=NATIVE_LIMITS[backend],harness_request_limit=None)


def replay_row(c):
    return dict(case=c["id"],kind="deterministic",decision="REUSE",reason="exact-source-replay")


def hindsight_choice(resp,*,max_tokens=MAX_TOKENS):
    if (set(resp)!={"model","answers","usage"} or resp["model"]!=hs.MODEL
            or set(resp["answers"])!={"refresh"}):
        raise ValueError("response identity")
    u=resp["usage"]
    if (set(u)!={"input_tokens","output_tokens"} or type(u["input_tokens"]) is not int
            or not 1<=u["input_tokens"]<=max_tokens or type(u["output_tokens"]) is not int
            or u["output_tokens"]!=0):
        raise ValueError("usage")
    a=resp["answers"]["refresh"]
    if set(a)!={"type","choice","confidence","probabilities"} or a["type"]!="choice":
        raise ValueError("answer shape")
    p=a["probabilities"]
    if set(p)!=set(LABELS) or not all(hs.number(v) for v in p.values()) or not math.isclose(sum(p.values()),1,abs_tol=1e-6):
        raise ValueError("probabilities")
    best=max(p.values())
    if (a["choice"] not in p or p[a["choice"]]!=best or not hs.number(a["confidence"])
            or not math.isclose(a["confidence"],max(0,(3*best-1)/2),abs_tol=1e-6)):
        raise ValueError("choice")
    return td.unique_winner(p) or "UNCERTAIN"


def validate(c,row,backend,*,max_tokens=MAX_TOKENS):
    if exact_replay(c):
        if row!=replay_row(c):
            raise ValueError("replay identity")
        return "REUSE"
    if (row.get("case")!=c["id"] or row.get("kind")!="model"
            or row.get("request_sha")!=request_sha(c,backend)):
        raise ValueError("request identity")
    if backend=="tdecision":
        if set(row)!={"case","kind","request_sha","prompt_ids","prompt_sha","label_ids","vocab","attempts","answer"}:
            raise ValueError("row shape")
        p,mass=td.validate_readout(row,LABELS,max_tokens=max_tokens)
        key=validate_choice(row["answer"],p,mass)
        return "UNCERTAIN" if key=="DEFER" else key
    if (set(row)!={"case","kind","request_sha","latency_ns","response"}
            or type(row["latency_ns"]) is not int or row["latency_ns"]<0):
        raise ValueError("row shape")
    return hindsight_choice(row["response"],max_tokens=max_tokens)


def observe(client,c,backend,journal,*,max_tokens=MAX_TOKENS):
    if exact_replay(c):
        return replay_row(c)
    ident=dict(case=c["id"],request_sha=request_sha(c,backend))
    if backend=="tdecision":
        row=td.observe_question(client,request(c,backend),ident,"refresh",3,journal,max_tokens=max_tokens)
        row["kind"]="model"
    else:
        td.append(journal,dict(kind="start",**ident))
        start=time.perf_counter_ns()
        try:
            response=client.answer(request(c,backend))
        except Exception as exc:
            td.append(journal,dict(kind="failure",**ident,error_class=type(exc).__name__))
            raise
        row=dict(ident,kind="model",response=response,latency_ns=time.perf_counter_ns()-start)
        td.append(journal,dict(kind="result",row=row))
    validate(c,row,backend,max_tokens=max_tokens)
    return row


def metrics(rows,choices):
    counts=Counter(dict(safe_reuse=0,missed_review=0,correct_review=0,unnecessary_review=0,review_calls=0))
    per_case={}
    for c,choice in zip(rows,choices,strict=True):
        action=route(choice)
        key=("safe_reuse" if c["gold"]=="REUSE" else "missed_review") if action=="REUSE" else (
             "correct_review" if c["gold"]=="REVIEW" else "unnecessary_review")
        counts[key]+=1
        counts["review_calls"]+=action=="REVIEW"
        per_case[c["id"]]=dict(gold=c["gold"],choice=choice,action=action,outcome=key)
    return dict(counts,per_case=per_case)


def baselines(rows):
    return {name:metrics(rows,keys) for name,keys in (
        ("always_review",["REVIEW"]*len(rows)),
        ("exact_identity",["REUSE" if exact_replay(c) else "REVIEW" for c in rows]),
        ("oracle",[c["gold"] for c in rows]))}


def costs(rows,backend):
    if backend=="tdecision":
        attempts=[a for r in rows for a in r.get("attempts",[])]
        return dict(physical_calls=len(attempts),input_tokens=sum(a["tokens_evaluated"] for a in attempts),
            output_tokens=sum(a["tokens_predicted"] for a in attempts),latency_ns=sum(a["latency_ns"] for a in attempts))
    model_rows=[r for r in rows if r["kind"]=="model"]
    return dict(physical_calls=len(model_rows),input_tokens=sum(r["response"]["usage"]["input_tokens"] for r in model_rows),
        output_tokens=0,latency_ns=sum(r["latency_ns"] for r in model_rows))


def summarize(rows,backend,*,max_tokens=MAX_TOKENS):
    order=roster()
    if type(rows) is not list or len(rows)>len(order):
        raise ValueError("row bound")
    observed=order[:len(rows)]
    choices=[validate(c,r,backend,max_tokens=max_tokens) for c,r in zip(observed,rows,strict=True)]
    return dict(observed_rows=len(rows),model_questions=sum(r["kind"]=="model" for r in rows),
                **costs(rows,backend),outcomes=metrics(observed,choices),baselines=baselines(observed))


def verify(data,backend):
    if len(data)>hs.MAX_RECEIPT:
        raise ValueError("receipt bound")
    version=hs.strict_load(data.splitlines()[0]).get("protocol")
    limits={"public-knowledge-refresh-v1":LEGACY_MAX_TOKENS,"public-knowledge-refresh-v2":MAX_TOKENS,
            "public-knowledge-refresh-v3":NATIVE_LIMITS[backend]}
    if version not in limits:
        raise ValueError("protocol version")
    limit=limits[version]
    return hs.verify_receipt(data,protocol_header=lambda:header(backend,max_tokens=limit),
        summarize=lambda rows:summarize(rows,backend,max_tokens=limit),expected_rows=14)


def run_hindsight(*,native=False):
    if (os.environ.get("GITHUB_ACTIONS"),os.environ.get("RUNNER_ENVIRONMENT"))!=("true","github-hosted"):
        raise ValueError("hosted-only")
    import torch
    from hindsight_decision import DecisionModel
    torch.set_num_threads(4)
    torch.set_num_interop_threads(1)
    start=time.perf_counter_ns()
    limit=NATIVE_LIMITS["hindsight"] if native else MAX_TOKENS
    options={} if native else {"max_request_tokens":limit}
    model=DecisionModel.from_pretrained("model",device="cpu",dtype="float32",**options)
    if model.settings.max_request_tokens!=limit:
        raise ValueError("effective model request limit")
    h=dict(header("hindsight",max_tokens=limit),source_sha=os.environ["GITHUB_SHA"],run_id=os.environ["GITHUB_RUN_ID"],
        run_attempt=os.environ["GITHUB_RUN_ATTEMPT"],init_ns=time.perf_counter_ns()-start)
    rows=[]
    with Path("receipt.jsonl").open("xb") as f,Path("attempts.jsonl").open("xb") as journal:
        td.append(f,h)
        for c in roster():
            row=observe(model,c,"hindsight",journal,max_tokens=limit)
            td.append(f,row)
            rows.append(row)
            print(c["id"],row["kind"],flush=True)
        td.append(f,dict(kind="summary",result=summarize(rows,"hindsight",max_tokens=limit)))


def run(backend):
    native=os.environ.get("PUBLIC_REFRESH_CONTEXT")=="native"
    limit=NATIVE_LIMITS[backend] if native else MAX_TOKENS
    if backend=="hindsight":
        run_hindsight(native=native)
    else:
        td.run_questions(lambda:header(backend,max_tokens=limit),lambda:((c,backend) for c in roster()),
            lambda client,c,b,journal:observe(client,c,b,journal,max_tokens=limit),
            lambda rows:summarize(rows,backend,max_tokens=limit))


if __name__=="__main__":
    backend=os.environ.get("PUBLIC_REFRESH_BACKEND")
    if backend not in BACKENDS:
        raise SystemExit("explicit PUBLIC_REFRESH_BACKEND required")
    hs.cli(lambda:run(backend),lambda data:verify(data,backend))
