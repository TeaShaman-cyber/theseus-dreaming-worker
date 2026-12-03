"""Research-only T-Decision comparison; no source or acceptance authority."""
import hashlib
import json
import math
import os
from pathlib import Path
import time

import hindsight_sufficiency as hs
import translated_local as translated
from hindsight_decision_probe import cli, number, verify_receipt
from nli_encoder import digest, wire

MODEL = "T-Decision-1"
REVISION = "7cbaf89118979efc15b6b1b9ba521aeb26209bcd"
WEIGHT_SHA = "dc36521c6b8964562f2f432dfa28b34717e78c63a647e784f518e35333ee4ebe"
ADAPTER_SHA = "012114fc738decb68edfb3ec072d3a7691c74ec41108c75e5306982dfa65328e"
RUNTIME = "4c92c5bfb7cab395af9fc0fe0939e34ae5083345"
QUESTIONS = ("relation", "sufficient")
LANGUAGES = ("en", "ru", "azure")
MAX_TOKENS = 1024
policy = hs.policy


def cases(lang):
    return translated.CASES if lang == "azure" else [c for c in hs.CASES if c["suite"] == lang]


def roster():
    return [(lang, c, q) for lang in LANGUAGES for c in cases(lang) for q in QUESTIONS]


def header():
    original = hs.header()
    translation = translated.hs_header()
    return dict(kind="header", protocol="tdecision-bilingual-v1", model=MODEL,
                revision=REVISION, weight_sha=WEIGHT_SHA, adapter_sha=ADAPTER_SHA,
                runtime=RUNTIME, quantization="Q8_0", original_sha=original["fixture_sha"],
                translated_sha=translation["fixture_sha"], translation_sha=translation["translation_sha"],
                threads=4, max_tokens=MAX_TOKENS, max_questions=len(roster()),
                max_physical_calls=2*len(roster()), cache_prompt=False, single_microbatch=True)


def request(c, qid):
    prior = hs.request(c, "joint")
    return dict(model=MODEL, state=prior["state"], questions={qid:prior["questions"][qid]})


def request_sha(c, qid):
    return hashlib.sha256(json.dumps(request(c,qid), ensure_ascii=False,
                                     separators=(",",":")).encode()).hexdigest()


def unique_winner(p):
    winners = [k for k,v in p.items() if v == max(p.values())]
    return winners[0] if len(winners)==1 else None


def token_vector(ids, vocab, limit):
    if (type(ids) is not list or not 1<=len(ids)<=limit
            or any(type(i) is not int or not 0<=i<vocab for i in ids)):
        raise ValueError("token identity/bound")


def attempt_scores(a, label_ids, prompt_len, expected_probs):
    if (set(a)!={"n_probs","tokens_evaluated","tokens_predicted","scores","latency_ns"}
            or a["n_probs"]!=expected_probs or type(a["tokens_evaluated"]) is not int
            or a["tokens_evaluated"]!=prompt_len or type(a["tokens_predicted"]) is not int
            or a["tokens_predicted"]!=1 or type(a["latency_ns"]) is not int or a["latency_ns"]<0):
        raise ValueError("physical call identity")
    scores={}
    for pair in a["scores"]:
        if not isinstance(pair,(tuple,list)) or len(pair)!=2:
            raise ValueError("score shape")
        logp,i=pair
        if (type(i) is not int or i not in label_ids or i in scores
                or type(logp) not in (int,float) or not math.isfinite(logp) or logp>1e-6):
            raise ValueError("label logprob")
        scores[i]=logp
    return scores


def distribution(scores, ids, labels):
    if set(scores)!=set(ids):
        raise ValueError("incomplete label scores")
    peak=max(scores.values())
    weights=[math.exp(scores[i]-peak) for i in ids]
    total=math.fsum(weights)
    mass=math.exp(peak)*total
    if not 0<mass<=1+1e-6:
        raise ValueError("label mass")
    return dict(zip(labels,[w/total for w in weights],strict=True)),mass


def validate_answer(answer, p, mass, qid):
    fields={"type","probabilities","confidence","x_label_mass"}
    fields |= {"choice"} if qid=="relation" else {"score","legend"}
    if set(answer)!=fields or answer["type"]!=("choice" if qid=="relation" else "score"):
        raise ValueError("answer shape")
    actual=answer["probabilities"]
    if (set(actual)!=set(p) or not all(number(v) for v in actual.values())
            or not all(math.isclose(actual[k],p[k],abs_tol=1e-6) for k in p)
            or not number(answer["confidence"])
            or type(answer["x_label_mass"]) not in (int,float)
            or not math.isclose(answer["x_label_mass"],mass,rel_tol=1e-6,abs_tol=1e-12)):
        raise ValueError("distribution")
    winner=unique_winner(p)
    top=list(p).index(max(p,key=p.get))
    if qid=="relation":
        if (answer["choice"] not in p or p[answer["choice"]]!=max(p.values())
                or not math.isclose(answer["confidence"],max(0,(3*max(p.values())-1)/2),abs_tol=1e-6)):
            raise ValueError("choice")
        return winner
    spread=math.fsum(abs(i-top)*v for i,v in enumerate(p.values()))
    expected=math.fsum(i*v for i,v in enumerate(p.values()))
    if (answer["legend"]!=dict(zip(("0","1","2"),hs.LEVELS))
            or type(answer["score"]) not in (int,float)
            or not math.isclose(answer["score"],expected,abs_tol=1e-6)
            or not math.isclose(answer["confidence"],max(0,1-spread/(2/3)),abs_tol=1e-6)):
        raise ValueError("score")
    return int(winner) if winner is not None else None


def validate_row(lang,c,qid,row):
    if (set(row)!={"language","case","question","request_sha","prompt_ids","prompt_sha",
                   "label_ids","vocab","attempts","answer"} or row["language"]!=lang
            or row["case"]!=c["id"] or row["question"]!=qid or row["request_sha"]!=request_sha(c,qid)):
        raise ValueError("request identity")
    labels=("S","C","N") if qid=="relation" else ("0","1","2")
    p,mass=validate_readout(row,labels)
    return validate_answer(row["answer"],p,mass,qid)


def validate_readout(row,labels,*,max_tokens=MAX_TOKENS):
    n=len(labels)
    vocab=row["vocab"]
    if type(vocab) is not int or not n<=vocab<=1000000:
        raise ValueError("vocab")
    prompt,ids=row["prompt_ids"],row["label_ids"]
    token_vector(prompt,vocab,max_tokens)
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
    return distribution(scores,ids,labels)


def summarize(rows):
    order=roster()
    if type(rows) is not list or len(rows)>len(order):
        raise ValueError("row bound")
    by={}
    costs={lang:dict(questions=0,physical_calls=0,input_tokens=0,output_tokens=0,latency_ns=0)
           for lang in LANGUAGES}
    for (lang,c,qid),r in zip(order,rows):
        by[lang,c["id"],qid]=validate_row(lang,c,qid,r)
        cost=costs[lang]
        cost["questions"]+=1
        for a in r["attempts"]:
            cost["physical_calls"]+=1
            cost["input_tokens"]+=a["tokens_evaluated"]
            cost["output_tokens"]+=a["tokens_predicted"]
            cost["latency_ns"]+=a["latency_ns"]
    languages={}
    for lang in LANGUAGES:
        pairs={c["id"]:tuple(by[lang,c["id"],q] for q in QUESTIONS) for c in cases(lang)
               if all((lang,c["id"],q) in by for q in QUESTIONS)}
        languages[lang]=hs.metrics(cases(lang),pairs)
    return dict(observed_questions=len(rows),physical_calls=sum(c["physical_calls"] for c in costs.values()),
                languages=languages,costs=costs)


def verify(data):
    return verify_receipt(data,protocol_header=header,summarize=summarize,expected_rows=len(roster()))


def append(f, row):
    f.write(wire(row)+b"\n")
    f.flush()


def physical_call(client,args,ids,identity,journal):
    append(journal,dict(kind="start",**identity,n_probs=args["n_probs"]))
    start=time.perf_counter_ns()
    try:
        resp=client._sync.post("/completion",json=args)
        resp.raise_for_status()
        value=resp.json()
        [position]=value["completion_probabilities"]
        selected=[(r["logprob"],r["id"]) for r in position["top_logprobs"] if r["id"] in ids]
        a=dict(n_probs=args["n_probs"],tokens_evaluated=value["tokens_evaluated"],
               tokens_predicted=value["tokens_predicted"],scores=selected,
               latency_ns=time.perf_counter_ns()-start)
        append(journal,dict(kind="result",**identity,attempt=a))
        return a,client._llama_row(ids,resp)
    except Exception as exc:
        append(journal,dict(kind="failure",**identity,error_class=type(exc).__name__))
        raise


def observe_question(client,req,identity,qid,n,journal,*,max_tokens=MAX_TOKENS):
    payload,plans=client._plan(req)
    [(ids,args)]=client._llama_calls(payload)
    [prompt]=payload["input_ids"]
    vocab=client._llama_vocab
    token_vector(prompt,vocab,max_tokens)
    token_vector(ids,vocab,n)
    if (len(ids)!=n or len(set(ids))!=n or args["prompt"]!=prompt
            or args["n_predict"]!=1 or args["cache_prompt"] is not False
            or args["n_probs"]!=min(vocab,256) or args["post_sampling_probs"] is not False):
        raise ValueError("adapter/runtime contract")
    identity=dict(identity,prompt_sha=digest(wire(prompt)))
    a,raw=physical_call(client,args,ids,identity,journal)
    attempts=[a]
    if raw is None and args["n_probs"]!=vocab:
        a,raw=physical_call(client,dict(args,n_probs=vocab),ids,identity,journal)
        attempts.append(a)
    if raw is None:
        raise ValueError("missing label IDs")
    response=client._answer(payload,plans,[raw])
    if (response["model"]!=MODEL or set(response["answers"])!={qid}
            or response["usage"]!={"input_tokens":len(prompt),"output_tokens":0}):
        raise ValueError("adapter response")
    return dict(identity,prompt_ids=prompt,label_ids=ids,vocab=vocab,attempts=attempts,
             answer=response["answers"][qid])


def observe(client,lang,c,qid,journal):
    identity=dict(language=lang,case=c["id"],question=qid,request_sha=request_sha(c,qid))
    row=observe_question(client,request(c,qid),identity,qid,3,journal)
    validate_row(lang,c,qid,row)
    return row


def run_questions(make_header,entries,observe_row,make_summary):
    if (os.environ.get("GITHUB_ACTIONS"),os.environ.get("RUNNER_ENVIRONMENT"))!=("true","github-hosted"):
        raise ValueError("hosted-only")
    from tdecision_adapter import TDecisionClient
    start=time.perf_counter_ns()
    client=TDecisionClient(url="http://127.0.0.1:18080",model_path="model/tokenizer",
                           backend="llama",concurrency=1,timeout=60)
    try:
        h=dict(make_header(),source_sha=os.environ["GITHUB_SHA"],run_id=os.environ["GITHUB_RUN_ID"],
               run_attempt=os.environ["GITHUB_RUN_ATTEMPT"],init_ns=time.perf_counter_ns()-start)
        rows=[]
        with Path("receipt.jsonl").open("xb") as f, Path("attempts.jsonl").open("xb") as journal:
            append(f,h)
            for entry in entries():
                row=observe_row(client,*entry,journal)
                append(f,row)
                rows.append(row)
                print(row.get("language",row.get("query")),
                      row.get("case",row.get("arm")),row.get("question",row.get("kind")),flush=True)
            append(f,dict(kind="summary",result=make_summary(rows)))
    finally:
        client.close()


def run():
    run_questions(header,roster,observe,summarize)


if __name__=="__main__":
    cli(run,verify)
