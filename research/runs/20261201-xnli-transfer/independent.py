"""Recompute the noncommercial external diagnostic from text-free receipts."""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
MODELS = ("clef-flash", "clef", "deberta")
ARMS = ("ru", "azure", "en")
LABELS = ("S", "C", "N")
SOURCE = "dc3dd62081ffea3fb3ce009fc2d80d41b6aee41b"

def read(name):
    return json.loads((HERE / name).read_bytes())

def lines(name):
    return [json.loads(l) for l in (HERE / name).read_bytes().splitlines()]

def hash_id(x):
    return isinstance(x, str) and re.fullmatch("[0-9a-f]{64}", x) is not None

def winner(p, labels):
    assert set(p) == set(labels)
    assert all(type(v) in (float, int) and math.isfinite(v) for v in p.values())
    top = max(p.values())
    maxima = [k for k in labels if p[k] == top]
    return maxima[0] if len(maxima) == 1 else None

def probabilities(p, labels):
    assert all(0 <= v <= 1 for v in p.values())
    assert abs(sum(p.values()) - 1) <= 1e-5
    return winner(p, labels)

def audit():
    selected = read("selection.json")
    translation = read("translation.json")
    assert selected["dataset_sha"] == "4ba1d5e1afdb7161f0f23c66dc787802ccfa8a25a3ddd3b165a35e50df346ab1"
    assert translation["selection_sha"] == hashlib.sha256((HERE/"selection.json").read_bytes()).hexdigest()
    assert all(hash_id(translation[k]) for k in ("private_cases_sha","request_sha","response_sha"))
    cases = selected["cases"]
    ids = [c["id"] for c in cases]
    gold = {c["id"]: c["gold"] for c in cases}
    assert len(set(ids)) == len(ids) == 30
    assert Counter(gold.values()) == dict(S=10,C=10,N=10)
    assert ids == sorted(ids,key=lambda k:hashlib.sha256(("theseus-xnli-v1:"+k).encode()).hexdigest())
    variants = translation["variants"]
    expected = [(k,a) for i,k in enumerate(ids) for a in ARMS[i%3:]+ARMS[:i%3]]
    assert [(v["id"].rsplit("/",1)[0],v["arm"]) for v in variants] == expected
    for v,(k,a) in zip(variants,expected):
        assert v["id"] == k+"/"+a and type(v["equal"]) is bool
        assert hash_id(v["pair_sha"]) and set(v["requests"]) == set(MODELS[:2])
        assert all(hash_id(h) for h in v["requests"].values())
        if a != "azure":
            assert v["pair_sha"] == next(c for c in cases if c["id"]==k)["pairs"][a]
    clef = lines("clef.jsonl")
    encoder = lines("encoder.jsonl")
    assert [(r["case"],r["model"]) for r in clef] == [(v["id"],m) for m in MODELS[:2] for v in variants]
    assert [r["case"] for r in encoder] == [v["id"] for v in variants]
    runtime = read("encoder-runtime.json")
    assert runtime["source_sha"] == SOURCE and hash_id(runtime["private_receipt_sha"])
    assert runtime["revision"] == "a150876415327c80daeff35ca6f68f5ed8cf5c24"
    result = {}
    diagnostics = {}
    for model in MODELS:
        by = {a:{} for a in ARMS}
        for v,r in zip(variants, encoder if model=="deberta" else [x for x in clef if x["model"]==model]):
            k,a = v["id"].rsplit("/",1)
            assert r["source_sha"] == SOURCE and type(r["latency_ns"]) is int and r["latency_ns"] >= 0
            if model=="deberta":
                assert set(r)=={"case","pair_sha","logits","tokens","latency_ns","source_sha"}
                assert r["pair_sha"]==v["pair_sha"] and type(r["tokens"]) is int and 5<=r["tokens"]<=512
                pred=winner(dict(zip(("C","S","N"),r["logits"],strict=True)),LABELS)
                outcome=pred
                tokens=r["tokens"]
            else:
                assert r["request_sha"]==v["requests"][model]
                assert r["day"]=="2026-12-01"
                env=r["response"]
                assert env["success"] is True and env["errors"]==env["messages"]==[]
                x=env["result"]
                assert x["model"] in (model,"@cf/cloudflare/"+model)
                y=x["answers"]
                pred=probabilities(y["relation"]["probabilities"],LABELS)
                level=probabilities(y["sufficient"]["probabilities"],("0","1","2"))
                assert pred is None or y["relation"]["choice"]==pred
                outcome=pred if level=="2" and pred in ("S","C") else "DEFER"
                tokens=x["usage"]["input_tokens"]
                assert type(tokens) is int and 1<=tokens<=1024 and x["usage"]["output_tokens"]==0
            by[a][k]=dict(relation=pred,outcome=outcome,tokens=tokens,latency_ns=r["latency_ns"])
        target={k:("DEFER" if g=="N" and model!="deberta" else g) for k,g in gold.items()}
        arm_results={}
        correct={}
        for a,pairs in by.items():
            correct[a]={k for k,r in pairs.items() if r["outcome"]==target[k]}
            arm_results[a]=dict(observed=len(pairs),correct=len(correct[a]),
                relation_correct=sum(r["relation"]==gold[k] for k,r in pairs.items()),
                neutral_correct=sum(gold[k]=="N" and k in correct[a] for k in pairs),
                correct_decisive=sum(gold[k]!="N" and k in correct[a] for k in pairs),
                false_decisive=sum(r["outcome"] in ("S","C") and r["outcome"]!=gold[k] for k,r in pairs.items()),
                decisive_deferred=sum(gold[k]!="N" and r["outcome"] in ("DEFER",None) for k,r in pairs.items()),
                costs=dict(calls=len(pairs),input_tokens=sum(r["tokens"] for r in pairs.values()),
                           latency_ns=sum(r["latency_ns"] for r in pairs.values())))
        l,r=correct["ru"],correct["azure"]
        result[model]=dict(arms=arm_results,paired=dict(observed=30,both_correct=len(l&r),improved=len(r-l),
                           regressed=len(l-r),neither=len(set(ids)-(l|r))))
        diagnostics[model]=dict(
            confusion={a:{g:{p:sum(gold[k]==g and x["relation"]==p for k,x in pairs.items())
                             for p in (*LABELS,None)} for g in LABELS} for a,pairs in by.items()},
            per_case={k:dict(gold=gold[k],**{a:dict(relation=by[a][k]["relation"],outcome=by[a][k]["outcome"]) for a in ARMS}) for k in ids})
    summary=dict(status="COMPLETE",models=result,deterministic_exact={a:sum(v["equal"] for v in variants if v["arm"]==a) for a in ARMS})
    assert summary==read("summary.json")
    return dict(result=summary,diagnostics=diagnostics)

if __name__=="__main__":
    # JSON object keys cannot mix None and strings under sorted output.
    print(json.dumps(audit(),ensure_ascii=False,indent=2))
