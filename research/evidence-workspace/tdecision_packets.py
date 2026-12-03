"""Research-only whole-packet sufficiency, independent of evidence selection."""
from pathlib import Path
import json

import tdecision_pairs as pairs
from hindsight_decision_probe import cli, verify_receipt
from tdecision_probe import (MODEL, REVISION, WEIGHT_SHA, ADAPTER_SHA, RUNTIME,
    MAX_TOKENS, digest, wire, validate_readout, observe_question, run_questions)

FIXTURE=Path(__file__).with_name("tdecision_packet_fixture.json")
FIXTURE_SHA="472a0459cadc025ced26fbea156eda986c3de414718e61180d54ebbbb0535b93"
LABELS={
    "FULL":"Enough applicable evidence to answer the question, including a supported negative answer.",
    "PARTIAL":"Some applicable evidence exists, but key facts, scope or resolution of a conflict are missing.",
    "NONE":"No applicable evidence answers any required part of the question.",
}


def coverage_label(p):
    n=len(set(p["gold"]) & set(p["ids"]))
    return ("NONE","PARTIAL","FULL")[n]


def roster():
    historical=[dict(p,gold=coverage_label(p)) for p in pairs.roster()]
    fresh=pairs.verified_json(FIXTURE.read_bytes(),FIXTURE_SHA)
    packets=historical+fresh
    if (len(packets)!=75 or len({(p["query"],p["arm"]) for p in packets})!=75
            or sum(not p["texts"] for p in packets)!=8
            or any(p["gold"] not in LABELS for p in packets)):
        raise ValueError("roster")
    return packets


def header():
    return dict(kind="header",protocol="tdecision-packets-v1",model=MODEL,
        revision=REVISION,weight_sha=WEIGHT_SHA,adapter_sha=ADAPTER_SHA,
        runtime=RUNTIME,quantization="Q8_0",retrieval_sha=pairs.RETRIEVAL_SHA,
        historical_summary_sha=pairs.SUMMARY_SHA,fresh_sha=FIXTURE_SHA,
        threads=4,max_tokens=MAX_TOKENS,max_packets=75,max_questions=67,
        max_physical_calls=134,cache_prompt=False,single_microbatch=True)


def identity(p):
    return dict(query=p["query"],arm=p["arm"])


def request(p):
    if not p["texts"]:
        raise ValueError("empty packet")
    instruction=("Assess whether the supplied records as a whole are sufficient to answer "
                 "the question. Use only evidence applicable to its exact scope, time and revision. "
                 "A supported negative answer counts as sufficient; unresolved conflict does not. "
                 "Related but inapplicable records are not partial evidence.")
    if p["arm"]!="fresh":
        instruction+=" This task requires two distinct supporting source records."
    return dict(model=MODEL,state=dict(question=p["question"],
        sources=[dict(source=i+1,text=text) for i,text in enumerate(p["texts"])]),
        questions={"sufficiency":dict(type="choice",instructions=instruction,criteria=LABELS)})


def request_sha(p):
    return digest(json.dumps(request(p),ensure_ascii=False,separators=(",",":")).encode())


def empty_row(p):
    if p["texts"]:
        raise ValueError("model question required")
    return dict(identity(p),kind="deterministic",decision="NONE",reason="empty-packet")


def validate_row(p,row):
    if not p["texts"]:
        if row!=empty_row(p):
            raise ValueError("empty bypass")
        return "NONE"
    if (set(row)!={"query","arm","kind","request_sha","prompt_ids","prompt_sha",
                  "label_ids","vocab","attempts","answer"} or row["kind"]!="model"
            or any(row[k]!=v for k,v in identity(p).items())
            or row["request_sha"]!=request_sha(p)):
        raise ValueError("request identity")
    probs,mass=validate_readout(row,list(LABELS))
    return pairs.validate_choice(row["answer"],probs,mass)


def bucket():
    return dict(confusion={f"{g}->{p}":0 for g in LABELS for p in (*LABELS,"DEFER")},
                physical_calls=0,input_tokens=0,output_tokens=0,latency_ns=0)


def account(b,p,row,key):
    b["confusion"][f'{p["gold"]}->{key}']+=1
    for a in row.get("attempts",[]):
        b["physical_calls"]+=1
        b["input_tokens"]+=a["tokens_evaluated"]
        b["output_tokens"]+=a["tokens_predicted"]
        b["latency_ns"]+=a["latency_ns"]


def summarize(rows):
    order=roster()
    if type(rows) is not list or len(rows)>len(order):
        raise ValueError("row bound")
    cohorts={k:bucket() for k in ("retrospective","fresh")}
    arms={k:bucket() for k in (*pairs.ARMS,"fresh")}
    languages={k:bucket() for k in ("en","ru","control")}
    by={}
    deferred=0
    for p,r in zip(order,rows):
        key=validate_row(p,r)
        deferred+=int(r["kind"]=="deterministic")
        cohort="fresh" if p["arm"]=="fresh" else "retrospective"
        for b in (cohorts[cohort],arms[p["arm"]],languages[p["language"]]):
            account(b,p,r,key)
        by.setdefault(p["query"],{})[p["arm"]]=dict(gold=p["gold"],decision=key)
    return dict(observed_packets=len(rows),deterministic_none=deferred,
        physical_calls=sum(b["physical_calls"] for b in cohorts.values()),
        cohorts=cohorts,arms=arms,languages=languages,per_case=by)


def verify(data):
    return verify_receipt(data,protocol_header=header,summarize=summarize,expected_rows=75)


def observe(client,p,journal):
    if not p["texts"]:
        return empty_row(p)
    ident=dict(identity(p),request_sha=request_sha(p))
    row=observe_question(client,request(p),ident,"sufficiency",len(LABELS),journal)
    row["kind"]="model"
    validate_row(p,row)
    return row


def run():
    run_questions(header,lambda: ((p,) for p in roster()),observe,summarize)


if __name__=="__main__":
    cli(run,verify)
