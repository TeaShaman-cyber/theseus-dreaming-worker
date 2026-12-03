"""Research-only source-anchored candidate choice (#188); no admission authority."""
from collections import Counter
import itertools
import json
import re
import sys

import quantitative as q
import quantitative_binding as b
from hindsight_decision_probe import cli, verify_receipt
from tdecision_pairs import validate_choice
from tdecision_probe import (MODEL, REVISION, WEIGHT_SHA, ADAPTER_SHA, RUNTIME,
    MAX_TOKENS, digest, validate_readout, observe_question, run_questions)

ARCHIVE=q.ROOT/"research/runs/20261203-semantic-binding"
FIXTURE_SHA="91eefaf2e328e888fff6bd2300dfb73e152ce8cccc1d9296fa72316c4e8c4b47"
CANDIDATE_SHA="ebab1f98591d08957f6d5695079aa2d054053564f0aa4d9787673195bdec25f6"
MAX_CANDIDATES=12
REVISION_RE=re.compile(r"(?<!\w)R[0-9]{1,12}(?!\w)")
METRIC_RE=re.compile(r"\b(?:p95|latency|задержк(?:а|и|у|е|ой))\b")
NUM=r"-?(?:0|[1-9][0-9]*)(?:[.,][0-9]+)?"
UNIT=r"(?:milliseconds?|microseconds?|seconds?|миллисекунд[аы]?|микросекунд[аы]?|секунд[аы]?|мкс|мс|ms|us|s|с)"
POINT=re.compile(rf"(?<![\w.,+\-])(?P<lower>{NUM}) (?P<unit>{UNIT})(?!\w)")
RANGE=re.compile(rf"\b(?:between|from|от) (?P<lower>{NUM}) (?:and|to|до) (?P<upper>{NUM}) (?P<unit>{UNIT})(?!\w)")
OPS={
    "<=":"<=",">=":">=","==":"==","!=":"!=","<":"<",">":">","≤":"<=","≥":">=",
    "at most":"<=","no more than":"<=","не более":"<=","ceiling":"<=",
    "верхняя допустимая граница":"<=","at least":">=","не менее":">=",
    "strictly below":"<","below":"<","less than":"<","строго меньше":"<","меньше":"<",
    "greater than":">","больше":">",
}
OP_RE=re.compile("|".join((r"(?<!\w)"+re.escape(x)+r"(?!\w)") if x[0].isalpha() else re.escape(x)
                          for x in sorted(OPS,key=len,reverse=True)))
INSTRUCTION=("Select exactly one candidate that faithfully binds the explicitly asserted record "
             "of the requested kind. Check the entire original text, including negation, quotations, "
             "conditions, corrections, metric, release identity, comparator and point versus range. "
             "A lexical match is not an assertion. Choose DEFER if no candidate binds one "
             "unambiguous asserted record. Do not decide whether a threshold is satisfied. "
             "Do not infer missing facts or source authority.")


def span(m,name=0):
    return dict(start=m.start(name),end=m.end(name),text=m.group(name))


def unit(value):
    if value in b.UNITS:
        return b.UNITS[value]
    if value.startswith(("millisecond","миллисекунд")):
        return "ms"
    if value.startswith(("microsecond","микросекунд")):
        return "us"
    return "s"


def values(text,kind):
    for pattern in ((POINT,) if kind=="claim" else (RANGE,POINT)):
        for m in pattern.finditer(text):
            u=unit(m["unit"])
            lo=m["lower"].replace(",",".")
            hi=m.groupdict().get("upper",lo).replace(",",".")
            fields=dict(unit=u)
            spans=dict(unit=span(m,"unit"))
            if kind=="claim":
                fields["threshold"]=lo
                spans["threshold"]=span(m,"lower")
            else:
                fields.update(lower=lo,upper=hi)
                spans.update(lower=span(m,"lower"),upper=span(m,"upper" if pattern is RANGE else "lower"))
            try:
                if q.quantity(lo,u)>q.quantity(hi,u):
                    continue
            except ValueError:
                continue
            yield fields,spans


def make_candidate(text,rev,metric,amount,op):
    fields,spans=amount
    fields=dict(fields,revision=rev.group(),metric="p95" if metric.group()=="p95" else "latency")
    spans=dict(spans,revision=span(rev),metric=span(metric))
    if op is not None:
        fields["op"]=OPS[op.group()]
        spans["op"]=span(op)
    return dict(fields=fields,spans=spans,source_sha=digest(text.encode()),
                source_text=text,record_span=[min(x["start"] for x in spans.values()),
                                              max(x["end"] for x in spans.values())])


def prepare(row):
    text=row["text"]
    kind=row["kind"]
    if type(text) is not str or not 1<=len(text)<=1024 or kind not in ("claim","observation"):
        raise ValueError("record shape")
    strict=b.bind_record(row)
    if strict is not None:
        return dict(row,route="strict",candidates=[strict])
    ops=list(OP_RE.finditer(text)) if kind=="claim" else [None]
    result=[]
    for args in itertools.product(REVISION_RE.finditer(text),METRIC_RE.finditer(text),values(text,kind),ops):
        candidate=make_candidate(text,*args)
        if candidate not in result:
            result.append(candidate)
            if len(result)>MAX_CANDIDATES:
                return dict(row,route="overflow",candidates=[])
    return dict(row,route="model" if result else "no-candidate",candidates=result)


def build_roster():
    path=ARCHIVE/"fixture.json"
    if q.sha(path)!=FIXTURE_SHA:
        raise ValueError("fixture identity")
    fresh=json.loads(path.read_bytes())
    if fresh["prior_sha"]!=b.FIXTURE_SHA:
        raise ValueError("prior identity")
    prior=b.load_fixture()
    rows=prior["records"]+fresh["fresh"]
    if len(rows)!=96 or len({r["id"] for r in rows})!=96:
        raise ValueError("roster")
    b.verify_historical({r["id"]:r for r in rows})
    return [prepare(r) for r in rows]


def roster():
    path=ARCHIVE/"candidates.json"
    if q.sha(path)!=CANDIDATE_SHA:
        raise ValueError("candidate identity")
    rows=json.loads(path.read_bytes())
    if rows!=build_roster():
        raise ValueError("candidate replay")
    return rows


def labels(r):
    return [f"C{i+1}" for i in range(len(r["candidates"]))]+["DEFER"]


def selected(r,key):
    if key=="DEFER":
        return None
    if key not in labels(r):
        raise ValueError("choice")
    return r["candidates"][labels(r).index(key)]


def describe(c):
    return "; ".join(f"{k}={v}@{c['spans'][k]['start']}:{c['spans'][k]['end']}"
                     for k,v in c["fields"].items()
                     if k in c["spans"])


def request(r):
    if r["route"]!="model":
        raise ValueError("deterministic bypass")
    criteria={key:describe(c) for key,c in zip(labels(r)[:-1],r["candidates"],strict=True)}
    criteria["DEFER"]="No candidate faithfully binds an unambiguous asserted record."
    return dict(model=MODEL,state=dict(text=r["text"],record_kind=r["kind"]),
        questions={"selection":dict(type="choice",instructions=INSTRUCTION,criteria=criteria)})


def request_sha(r):
    return digest(json.dumps(request(r),ensure_ascii=False,separators=(",",":")).encode())


def header():
    rows=roster()
    n=sum(r["route"]=="model" for r in rows)
    return dict(kind="header",protocol="semantic-binding-v1",model=MODEL,revision=REVISION,
        weight_sha=WEIGHT_SHA,adapter_sha=ADAPTER_SHA,runtime=RUNTIME,quantization="Q8_0",
        fixture_sha=FIXTURE_SHA,candidate_sha=CANDIDATE_SHA,prior_sha=b.FIXTURE_SHA,
        max_rows=len(rows),max_questions=n,max_physical_calls=2*n,max_tokens=MAX_TOKENS,
        threads=4,cache_prompt=False,single_microbatch=True)


def deterministic(r):
    return dict(case=r["id"],kind="deterministic",route=r["route"],
                decision="C1" if r["route"]=="strict" else "DEFER")


def validate_row(r,row):
    if r["route"]!="model":
        if row!=deterministic(r):
            raise ValueError("deterministic identity")
        return row["decision"]
    if (set(row)!={"case","kind","request_sha","prompt_ids","prompt_sha",
                  "label_ids","vocab","attempts","answer"} or row["kind"]!="model"
            or row["case"]!=r["id"] or row["request_sha"]!=request_sha(r)):
        raise ValueError("request identity")
    probs,mass=validate_readout(row,labels(r))
    return validate_choice(row["answer"],probs,mass)


def observe(client,r,journal):
    if r["route"]!="model":
        return deterministic(r)
    row=observe_question(client,request(r),dict(case=r["id"],request_sha=request_sha(r)),
                         "selection",len(labels(r)),journal)
    row["kind"]="model"
    validate_row(r,row)
    return row


def oracle(r):
    if r["gold"] is not None:
        for i,c in enumerate(r["candidates"]):
            if c["fields"]==r["gold"]:
                return f"C{i+1}"
    return "DEFER"


def baseline_key(r,condition):
    if condition=="oracle":
        return oracle(r)
    if r["route"]=="strict" or (condition=="first" and r["route"]=="model"):
        return "C1"
    return "DEFER"


def aggregate(rows,keys):
    records={}
    for r,key in zip(rows,keys,strict=True):
        candidate=selected(r,key)
        records[r["id"]]=dict(decision=key,route=r["route"],binding=candidate,
                             grade=b.grade(r["gold"],candidate),available=oracle(r)!="DEFER")
    pairs={}
    for p in b.load_fixture()["pairs"]:
        if p["claim"] in records and p["observation"] in records:
            c,o=(records[p[k]]["binding"] for k in ("claim","observation"))
            pairs[p["id"]]=b.evaluate_fields(p,c["fields"] if c else None,o["fields"] if o else None)
    return dict(counts=b.summarize(records,{r["id"]:r for r in rows}),records=records,pairs=pairs)


def baselines():
    rows=roster()
    return dict(records=len(rows),routes=dict(Counter(r["route"] for r in rows)),
        model_questions=sum(r["route"]=="model" for r in rows),
        **{v:aggregate(rows,[baseline_key(r,v) for r in rows]) for v in ("strict","first","oracle")})


def summarize(rows):
    order=roster()
    if type(rows) is not list or len(rows)>len(order):
        raise ValueError("row bound")
    observed=order[:len(rows)]
    keys=[validate_row(r,row) for r,row in zip(observed,rows,strict=True)]
    attempts=[a for row in rows for a in row.get("attempts",[])]
    return dict(observed_rows=len(rows),model_questions=sum(r["route"]=="model" for r in observed),
        physical_calls=len(attempts),input_tokens=sum(a["tokens_evaluated"] for a in attempts),
        output_tokens=sum(a["tokens_predicted"] for a in attempts),latency_ns=sum(a["latency_ns"] for a in attempts),
        result=aggregate(observed,keys))


def verify(data):
    return verify_receipt(data,protocol_header=header,summarize=summarize,expected_rows=96)


def run():
    run_questions(header,lambda: ((r,) for r in roster()),observe,summarize)


if __name__=="__main__":
    if sys.argv[1:]==["freeze"]:
        print(json.dumps(build_roster(),ensure_ascii=False,sort_keys=True,indent=2))
    elif sys.argv[1:]==["baselines"]:
        print(json.dumps(baselines(),ensure_ascii=False,sort_keys=True,indent=2))
    else:
        cli(run,verify)
