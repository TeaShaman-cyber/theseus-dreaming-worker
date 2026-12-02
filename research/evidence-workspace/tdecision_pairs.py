"""Research-only pair selection on exact public SS #392 packets."""
from itertools import combinations
import json
import math
import os
from pathlib import Path
import time

from hindsight_decision_probe import cli, number, verify_receipt
from tdecision_probe import (MODEL, REVISION, WEIGHT_SHA, ADAPTER_SHA, RUNTIME,
    MAX_TOKENS, digest, wire, append, token_vector, attempt_scores, distribution,
    unique_winner, physical_call)

ARCHIVE = Path(__file__).resolve().parents[1] / "runs/20261202-tdecision"
RETRIEVAL_SHA = "4cb0022b929d35ec13ae0dd6c86d66c7e7fe850270332b2205ee78d257739f77"
SUMMARY_SHA = "8415eb769f3b7e5cb68f3cfae3a8f42af3e010e789f1cdb0786437d025b9736f"
ARMS = ("recall", "hybrid", "hybrid_cross")
OUTCOMES = ("grounded", "wrong_selection", "deferred_incomplete", "missed_available")


def verified_json(raw, expected):
    if digest(raw)!=expected:
        raise ValueError("archive identity")
    return json.loads(raw)


def roster():
    source=verified_json((ARCHIVE/"ss-retrieval.json").read_bytes(),RETRIEVAL_SHA)
    prior=verified_json((ARCHIVE/"ss-agent-summary.json").read_bytes(),SUMMARY_SHA)
    docs={d["id"]:d["text"] for d in source["docs"]}
    queries={q["id"]:q for q in source["queries"]}
    packets=[]
    rows=[r for r in source["results"] if r["query"]!="exact"]
    for i,r in enumerate(rows):
        q=queries[r["query"]]
        for arm in ARMS[i%3:]+ARMS[:i%3]:
            ids=r["orders"][arm][:5]
            if len(set(ids))!=len(ids) or r["gold"]!=q["gold"]:
                raise ValueError("packet identity")
            packets.append(dict(query=q["id"],arm=arm,language=q["lang"],
                question=q["text"],ids=ids,texts=[docs[k] for k in ids],
                gold=q["gold"],prior=prior["per_case"][q["id"]][arm]))
    if (len(packets)!=51 or len({(p["query"],p["arm"]) for p in packets})!=51
            or sum(len(p["ids"])<2 for p in packets)!=8):
        raise ValueError("roster")
    return packets


def header():
    return dict(kind="header",protocol="tdecision-pairs-v1",model=MODEL,
        revision=REVISION,weight_sha=WEIGHT_SHA,adapter_sha=ADAPTER_SHA,
        runtime=RUNTIME,quantization="Q8_0",retrieval_sha=RETRIEVAL_SHA,
        historical_summary_sha=SUMMARY_SHA,threads=4,max_tokens=MAX_TOKENS,
        max_packets=51,max_questions=43,max_physical_calls=86,
        cache_prompt=False,single_microbatch=True)


def identity(p):
    return dict(query=p["query"],arm=p["arm"])


def pairs(p):
    return {f"pair-{i+1}-{j+1}":(i,j) for i,j in combinations(range(len(p["ids"])),2)}


def options(p):
    choices={k:f"Sources {i+1} and {j+1}" for k,(i,j) in pairs(p).items()}
    choices["DEFER"]="No two distinct supplied sources together answer the question."
    return choices


def request(p):
    if len(p["ids"])<2:
        raise ValueError("deterministic deferral")
    return dict(model=MODEL,state=dict(question=p["question"],
        sources=[dict(source=i+1,text=text) for i,text in enumerate(p["texts"])]),
        questions={"selection":dict(type="choice",
            instructions="Select the two distinct supplied source records that together answer the question. A related topic is not enough. If two supporting records are not available, select DEFER. Never invent a source.",
            criteria=options(p))})


def request_sha(p):
    return digest(json.dumps(request(p),ensure_ascii=False,separators=(",",":")).encode())


def complete(p):
    return bool(p["gold"]) and set(p["gold"])<=set(p["ids"])


def selected(p,key):
    if key=="DEFER":
        return set()
    return {p["ids"][i] for i in pairs(p)[key]}


def outcome(p,key):
    if key=="DEFER":
        return "missed_available" if complete(p) else "deferred_incomplete"
    return "grounded" if selected(p,key)==set(p["gold"]) else "wrong_selection"


def deferred_row(p):
    if len(p["ids"])>=2:
        raise ValueError("model question required")
    return dict(identity(p),kind="deterministic",decision="DEFER",reason="fewer-than-two")


def validate_row(p,row):
    if len(p["ids"])<2:
        if row!=deferred_row(p):
            raise ValueError("deterministic bypass")
        return "DEFER"
    if (set(row)!={"query","arm","kind","request_sha","prompt_ids","prompt_sha",
                  "label_ids","vocab","attempts","answer"} or row["kind"]!="model"
            or any(row[k]!=v for k,v in identity(p).items())
            or row["request_sha"]!=request_sha(p)):
        raise ValueError("request identity")
    labels=list(options(p))
    n=len(labels)
    vocab=row["vocab"]
    if type(vocab) is not int or not n<=vocab<=1000000:
        raise ValueError("vocab")
    prompt,ids=row["prompt_ids"],row["label_ids"]
    token_vector(prompt,vocab,MAX_TOKENS)
    token_vector(ids,vocab,n)
    if len(ids)!=n or len(set(ids))!=n or row["prompt_sha"]!=digest(wire(prompt)):
        raise ValueError("prompt/label identity")
    attempts=row["attempts"]
    if type(attempts) is not list or not 1<=len(attempts)<=2:
        raise ValueError("physical call bound")
    first=min(vocab,256)
    scores=attempt_scores(attempts[0],ids,len(prompt),first)
    if len(attempts)==2:
        if set(scores)==set(ids) or first==vocab:
            raise ValueError("unnecessary retry")
        scores=attempt_scores(attempts[1],ids,len(prompt),vocab)
    probs,mass=distribution(scores,ids,labels)
    a=row["answer"]
    if (set(a)!={"type","choice","probabilities","confidence","x_label_mass"}
            or a["type"]!="choice" or a["choice"] not in probs
            or probs[a["choice"]]!=max(probs.values())):
        raise ValueError("choice")
    actual=a["probabilities"]
    if (set(actual)!=set(probs) or not all(number(v) for v in actual.values())
            or not all(math.isclose(actual[k],probs[k],abs_tol=1e-6) for k in probs)
            or not number(a["confidence"])
            or not math.isclose(a["confidence"],max(0,(n*max(probs.values())-1)/(n-1)),abs_tol=1e-6)
            or type(a["x_label_mass"]) not in (int,float)
            or not math.isclose(a["x_label_mass"],mass,rel_tol=1e-6,abs_tol=1e-12)):
        raise ValueError("distribution")
    return unique_winner(probs) or "DEFER"


def bucket():
    return dict(observed=0,available=0,grounded=0,wrong_selection=0,
        deferred_incomplete=0,missed_available=0,invalid=0,
        wrong_incomplete=0,physical_calls=0,input_tokens=0,output_tokens=0,latency_ns=0)


def account(b,p,row,key):
    b["observed"]+=1
    b["available"]+=int(complete(p))
    verdict=outcome(p,key)
    b[verdict]+=1
    b["wrong_incomplete"]+=int(verdict=="wrong_selection" and not complete(p))
    for a in row.get("attempts",[]):
        b["physical_calls"]+=1
        b["input_tokens"]+=a["tokens_evaluated"]
        b["output_tokens"]+=a["tokens_predicted"]
        b["latency_ns"]+=a["latency_ns"]


def summarize(rows):
    order=roster()
    if type(rows) is not list or len(rows)>len(order):
        raise ValueError("row bound")
    arms={arm:bucket() for arm in ARMS}
    languages={lang:bucket() for lang in ("en","ru","control")}
    by={}
    deferred=0
    for p,r in zip(order,rows):
        key=validate_row(p,r)
        deferred+=int(r["kind"]=="deterministic")
        account(arms[p["arm"]],p,r,key)
        account(languages[p["language"]],p,r,key)
        by.setdefault(p["query"],{})[p["arm"]]=dict(decision=key,
            selected=sorted(selected(p,key)),complete=complete(p),outcome=outcome(p,key),
            historical=p["prior"])
    return dict(observed_packets=len(rows),deterministic_deferrals=deferred,
        physical_calls=sum(b["physical_calls"] for b in arms.values()),
        arms=arms,languages=languages,per_case=by)


def verify(data):
    return verify_receipt(data,protocol_header=header,summarize=summarize,expected_rows=51)


def observe(client,p,journal):
    if len(p["ids"])<2:
        return deferred_row(p)
    req=request(p)
    payload,plans=client._plan(req)
    [(ids,args)]=client._llama_calls(payload)
    [prompt]=payload["input_ids"]
    vocab=client._llama_vocab
    n=len(options(p))
    token_vector(prompt,vocab,MAX_TOKENS)
    token_vector(ids,vocab,n)
    if (len(ids)!=n or len(set(ids))!=n or args["prompt"]!=prompt
            or args["n_predict"]!=1 or args["cache_prompt"] is not False
            or args["n_probs"]!=min(vocab,256) or args["post_sampling_probs"] is not False):
        raise ValueError("adapter/runtime contract")
    ident=dict(identity(p),request_sha=request_sha(p),prompt_sha=digest(wire(prompt)))
    a,raw=physical_call(client,args,ids,ident,journal)
    attempts=[a]
    if raw is None and args["n_probs"]!=vocab:
        a,raw=physical_call(client,dict(args,n_probs=vocab),ids,ident,journal)
        attempts.append(a)
    if raw is None:
        raise ValueError("missing label IDs")
    response=client._answer(payload,plans,[raw])
    if (response["model"]!=MODEL or set(response["answers"])!={"selection"}
            or response["usage"]!={"input_tokens":len(prompt),"output_tokens":0}):
        raise ValueError("adapter response")
    row=dict(ident,kind="model",prompt_ids=prompt,label_ids=ids,vocab=vocab,
        attempts=attempts,answer=response["answers"]["selection"])
    validate_row(p,row)
    return row


def run():
    if (os.environ.get("GITHUB_ACTIONS"),os.environ.get("RUNNER_ENVIRONMENT"))!=("true","github-hosted"):
        raise ValueError("hosted-only")
    from tdecision_adapter import TDecisionClient
    start=time.perf_counter_ns()
    client=TDecisionClient(url="http://127.0.0.1:18080",model_path="model/tokenizer",
        backend="llama",concurrency=1,timeout=60)
    try:
        h=dict(header(),source_sha=os.environ["GITHUB_SHA"],run_id=os.environ["GITHUB_RUN_ID"],
            run_attempt=os.environ["GITHUB_RUN_ATTEMPT"],init_ns=time.perf_counter_ns()-start)
        rows=[]
        with Path("receipt.jsonl").open("xb") as f, Path("attempts.jsonl").open("xb") as journal:
            append(f,h)
            for p in roster():
                row=observe(client,p,journal)
                append(f,row)
                rows.append(row)
                print(p["query"],p["arm"],row["kind"],flush=True)
            append(f,dict(kind="summary",result=summarize(rows)))
    finally:
        client.close()


if __name__=="__main__":
    cli(run,verify)
