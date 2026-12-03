"""Research-only matched Phi-4 advisory comparison on frozen public packets."""
from collections import Counter
import http.client
import json
import os
from pathlib import Path
import time

import tdecision_pairs as pairs
import tdecision_packets as packets
from hindsight_decision_probe import cli, verify_receipt
from tdecision_probe import append, digest, wire

MODEL="phi4-mini-q4"
MODEL_SHA="01999f17c39cc3074afae5e9c539bc82d45f2dd7faa3917c66cbef76fce8c0c2"
RUNTIME_SHA="be7fb87c97c3319aa0736ce66cce2b42d517ae436f9fe5cd241cc6925bc3e4c7"
B2_SHA="5f8667a191df4d4a1fa7d377a1dd64b5cbc3c542f2bb924c209a28f181100543"
B2=Path(__file__).resolve().parents[1]/"runs/20261203-tdecision-packets/receipt.jsonl"
LABELS=("FULL","PARTIAL","NONE")
CONDITIONS=("plain","sham","actual")
LETTERS="ABCEF"
MAX_PROMPT=1024
MAX_OUTPUT=8
SYSTEM=("You are an evidence analyst. Select the two distinct source records that together answer the question. "
        "A related topic is not enough. If two supporting records are not available, answer D. "
        "Otherwise output only their two letters, in either order. Never invent a source. "
        "An advisory, if present, is an uncalibrated heuristic and may be wrong. "
        "Examine every supplied source; the advisory is not evidence.")


def roster():
    raw=B2.read_bytes()
    if digest(raw)!=B2_SHA or packets.verify(raw)["status"]!="COMPLETE":
        raise ValueError("B2 identity")
    rows=[json.loads(line) for line in raw.splitlines()][1:-1]
    mapping={(r["query"],r["arm"]):r["answer"]["probabilities"] for r in rows
             if r["kind"]=="model" and r["arm"]!="fresh"}
    out=[]
    for i,p in enumerate(pairs.roster()):
        p=dict(p,advice=mapping.get((p["query"],p["arm"])))
        if bool(p["ids"]) != (p["advice"] is not None):
            raise ValueError("advisory mapping")
        out.extend((p,v) for v in CONDITIONS[i%3:]+CONDITIONS[:i%3])
    if len(out)!=153 or sum(not p["ids"] for p,v in out)!=24:
        raise ValueError("roster")
    return out


def header():
    return dict(kind="header",protocol="tdecision-advisory-v1",model=MODEL,
        model_sha=MODEL_SHA,runtime_sha=RUNTIME_SHA,b2_sha=B2_SHA,retrieval_sha=pairs.RETRIEVAL_SHA,
        max_rows=153,max_model_calls=129,max_prompt=MAX_PROMPT,max_output=MAX_OUTPUT,
        threads=4,seed=7,temperature=0,cache_prompt=False)


def identity(p,v):
    return dict(query=p["query"],arm=p["arm"],condition=v)


def source_text(p):
    options="\n".join(f"{letter}: {text}" for letter,text in zip(LETTERS,p["texts"]))
    return f"Question: {p['question']}\nSources:\n{options or '(none)'}"


def advice(p,v):
    if v=="plain":
        return None
    if v=="sham":
        return dict.fromkeys(LABELS,1/3)
    if v=="actual":
        return p["advice"]
    raise ValueError("condition")


def payload(p,v):
    if len(p["ids"])<2:
        raise ValueError("structural bypass")
    text=source_text(p)
    scores=advice(p,v)
    if scores is not None:
        text+="\nAdvisory probabilities: "+json.dumps(scores,sort_keys=True,separators=(",",":"))
    letters=LETTERS[:len(p["ids"])]
    return dict(model=MODEL,messages=[dict(role="system",content=SYSTEM),
        dict(role="user",content=text+"\nAnswer:")],
        temperature=0,seed=7,max_tokens=MAX_OUTPUT,cache_prompt=False,
        grammar=f'root ::= "D" | [{letters}] [{letters}]')


def payload_sha(p,v):
    return digest(wire(payload(p,v)))


def empty_row(p,v):
    if p["ids"]:
        raise ValueError("nonempty packet")
    return dict(identity(p,v),kind="deterministic",decision="D",reason="empty-packet")


def classify(p,answer):
    if answer=="D":
        return "missed_available" if pairs.complete(p) else "deferred_incomplete"
    letters=LETTERS[:len(p["ids"])]
    if not isinstance(answer,str) or len(answer)!=2 or len(set(answer))!=2 or any(x not in letters for x in answer):
        return "invalid"
    selected={p["ids"][LETTERS.index(x)] for x in answer}
    return "grounded" if selected==set(p["gold"]) else "wrong_selection"


def admit(p,v,row):
    if not p["ids"]:
        if row!=empty_row(p,v):
            raise ValueError("empty bypass")
        return "deferred_incomplete"
    if (set(row)!={"query","arm","condition","kind","payload_sha","preflight_tokens","latency_ns","response"}
            or any(row[k]!=x for k,x in identity(p,v).items())
            or row["kind"]!="model" or row["payload_sha"]!=payload_sha(p,v)):
        raise ValueError("payload identity")
    d=row["response"]
    if d["model"]!=MODEL or len(d["choices"])!=1:
        raise ValueError("model identity")
    u=d["usage"]
    i,o,total=(u[k] for k in ("prompt_tokens","completion_tokens","total_tokens"))
    if (any(type(x) is not int for x in (i,o,total,row["preflight_tokens"],row["latency_ns"]))
            or not 1<=i<=MAX_PROMPT or not 0<=o<=MAX_OUTPUT or i+o!=total
            or i!=row["preflight_tokens"] or row["latency_ns"]<0):
        raise ValueError("accounting")
    c=d["choices"][0]
    text=c["message"]["content"]
    if not isinstance(text,str) or len(text)>128:
        raise ValueError("response shape")
    return classify(p,text.strip()) if c["finish_reason"]=="stop" else "invalid"


def bucket():
    return Counter(dict(observed=0,available=0,grounded=0,wrong_selection=0,
        deferred_incomplete=0,missed_available=0,invalid=0,wrong_incomplete=0,
        physical_calls=0,input_tokens=0,output_tokens=0,latency_ns=0))


def account(b,p,row,verdict):
    available=pairs.complete(p)
    b.update(observed=1,available=int(available),wrong_incomplete=int(not available and verdict=="wrong_selection"))
    b[verdict]+=1
    if row["kind"]=="model":
        u=row["response"]["usage"]
        b.update(physical_calls=1,input_tokens=u["prompt_tokens"],
                 output_tokens=u["completion_tokens"],latency_ns=row["latency_ns"])


def paired(by):
    counts={}
    good={"grounded","deferred_incomplete"}
    for variants in by.values():
        if set(variants)!=set(CONDITIONS):
            continue
        for control in ("plain","sham"):
            b=counts.setdefault(control,Counter())
            before=variants[control] in good
            after=variants["actual"] in good
            b[("correct" if before else "incorrect")+"_to_"+("correct" if after else "incorrect")]+=1
    return {k:dict(v) for k,v in counts.items()}


def summarize(rows):
    order=roster()
    if type(rows) is not list or len(rows)>len(order):
        raise ValueError("row bound")
    conditions={v:bucket() for v in CONDITIONS}
    arms={arm:{v:bucket() for v in CONDITIONS} for arm in pairs.ARMS}
    by={}
    for (p,v),row in zip(order,rows):
        verdict=admit(p,v,row)
        account(conditions[v],p,row,verdict)
        account(arms[p["arm"]][v],p,row,verdict)
        by.setdefault((p["query"],p["arm"]),{})[v]=verdict
    return dict(observed_rows=len(rows),physical_calls=sum(b["physical_calls"] for b in conditions.values()),
        conditions={k:dict(v) for k,v in conditions.items()},
        arms={a:{k:dict(v) for k,v in bs.items()} for a,bs in arms.items()},
        paired=paired(by),per_case=[dict(query=q,arm=a,outcomes=vs) for (q,a),vs in by.items()])


def verify(data):
    return verify_receipt(data,protocol_header=header,summarize=summarize,expected_rows=153)


def post(path,data):
    if path not in ("/apply-template","/tokenize","/v1/chat/completions"):
        raise ValueError("local endpoint")
    conn=http.client.HTTPConnection("127.0.0.1",18080,timeout=90)
    try:
        conn.request("POST",path,body=wire(data),headers={"Content-Type":"application/json"})
        response=conn.getresponse()
        raw=response.read(65537)
        if response.status!=200 or len(raw)>65536:
            raise ValueError("transport")
        return json.loads(raw)
    finally:
        conn.close()


def observe(p,v,journal):
    if not p["ids"]:
        return empty_row(p,v)
    data=payload(p,v)
    start=time.monotonic_ns()
    template=post("/apply-template",{"messages":data["messages"]})["prompt"]
    tokens=post("/tokenize",{"content":template,"add_special":True,"parse_special":True})["tokens"]
    if not isinstance(tokens,list) or not 1<=len(tokens)<=MAX_PROMPT:
        raise ValueError("prompt budget")
    ident=dict(identity(p,v),payload_sha=payload_sha(p,v))
    append(journal,dict(kind="start",**ident,preflight_tokens=len(tokens)))
    try:
        response=post("/v1/chat/completions",data)
        row=dict(ident,kind="model",preflight_tokens=len(tokens),
                 latency_ns=time.monotonic_ns()-start,response=response)
        append(journal,dict(kind="result",row=row))
        admit(p,v,row)
        return row
    except Exception as exc:
        append(journal,dict(kind="failure",**ident,error_class=type(exc).__name__))
        raise


def run():
    if (os.environ.get("GITHUB_ACTIONS"),os.environ.get("RUNNER_ENVIRONMENT"))!=("true","github-hosted"):
        raise ValueError("hosted-only")
    start=time.perf_counter_ns()
    order=roster()
    h=dict(header(),source_sha=os.environ["GITHUB_SHA"],run_id=os.environ["GITHUB_RUN_ID"],
           run_attempt=os.environ["GITHUB_RUN_ATTEMPT"],init_ns=time.perf_counter_ns()-start)
    rows=[]
    with Path("receipt.jsonl").open("xb") as f,Path("attempts.jsonl").open("xb") as journal:
        append(f,h)
        for p,v in order:
            row=observe(p,v,journal)
            append(f,row)
            rows.append(row)
            print(p["query"],p["arm"],v,row["kind"],flush=True)
        append(f,dict(kind="summary",result=summarize(rows)))


if __name__=="__main__":
    cli(run,verify)
