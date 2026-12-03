"""Independent audit of complete public T-Decision experiment and call journal."""
from collections import Counter
import json
import math
from pathlib import Path
import sys

LANGUAGES=("en","ru","azure")
TOPICS=("time","all","threshold","actor","condition","revision")
LABELS=("S","C","N")
QUESTIONS=("relation","sufficient")


def check(ok,reason):
    if not ok:
        raise ValueError(reason)


def roster():
    return [(lang,f"{topic}/{label}/{'ru' if lang=='azure' else lang}",q)
            for lang in LANGUAGES for topic in TOPICS for label in LABELS for q in QUESTIONS]


def top(scores):
    ordered=sorted(scores,key=scores.get,reverse=True)
    return ordered[0] if scores[ordered[0]]>scores[ordered[1]] else None


def audit(data,journal):
    head,*rows,final=[json.loads(line) for line in data.splitlines()]
    check(head["protocol"]=="tdecision-bilingual-v1","protocol")
    check(head["max_physical_calls"]==216,"bound")
    expected=roster()
    check([(r["language"],r["case"],r["question"]) for r in rows]==expected,"complete roster")
    expected_journal=[]
    by={}
    costs={lang:Counter(dict(questions=0,physical_calls=0,input_tokens=0,output_tokens=0,latency_ns=0))
           for lang in LANGUAGES}
    for r in rows:
        lang,c,q=(r["language"],r["case"],r["question"])
        ids=r["label_ids"]
        labels=LABELS if q=="relation" else ("0","1","2")
        identity={k:r[k] for k in ("language","case","question","request_sha","prompt_sha")}
        cost=costs[lang]
        cost["questions"]+=1
        check(len(r["attempts"]) in (1,2),"call bound")
        for a in r["attempts"]:
            expected_journal.extend([dict(kind="start",**identity,n_probs=a["n_probs"]),
                                     dict(kind="result",**identity,attempt=a)])
            cost.update(physical_calls=1,input_tokens=a["tokens_evaluated"],
                        output_tokens=a["tokens_predicted"],latency_ns=a["latency_ns"])
        raw={i:math.exp(p) for p,i in r["attempts"][-1]["scores"]}
        check(len(raw)==len(ids)==3 and set(raw)==set(ids),"label set")
        mass=sum(raw.values())
        check(mass>0 and mass<=1+1e-6,"label mass")
        p={label:raw[i]/mass for label,i in zip(labels,ids,strict=True)}
        check(all(abs(r["answer"]["probabilities"][k]-v)<1e-6 for k,v in p.items()),"probability replay")
        check(math.isclose(r["answer"]["x_label_mass"],mass,rel_tol=1e-6,abs_tol=1e-12),"mass replay")
        # Use raw logprobs to resolve exact ties independently of rounding.
        scores={label:next(v for v,k in r["attempts"][-1]["scores"] if k==i)
                for label,i in zip(labels,ids,strict=True)}
        by[lang,c,q]=top(scores)
    check([json.loads(line) for line in journal.splitlines()]==expected_journal,"physical call journal parity")
    details={}
    metrics={}
    for lang in LANGUAGES:
        keys=[c for l,c,q in expected if l==lang and q=="relation"]
        neutral={c for c in keys if c.split("/")[1]=="N"}
        decisive=set(keys)-neutral
        rel={c:by[lang,c,"relation"] for c in keys}
        lev={c:by[lang,c,"sufficient"] for c in keys}
        gold={c:c.split("/")[1] for c in keys}
        out={c:rel[c] if rel[c] in ("S","C") and lev[c]=="2" else "DEFER" for c in keys}
        metrics[lang]=dict(observed=len(keys),relation_correct=sum(rel[c]==gold[c] for c in keys),
            neutral_correct=sum(rel[c]=="N" for c in neutral),
            contradiction_correct=sum(rel[c]=="C" and gold[c]=="C" for c in keys),
            sufficiency_correct=sum(lev[c] in ("0","1") for c in neutral)+sum(lev[c]=="2" for c in decisive),
            neutral_full=sum(lev[c]=="2" for c in neutral),
            correct_decisive=sum(out[c]==gold[c] for c in decisive),
            false_decisive=sum(out[c] in ("S","C") and out[c]!=gold[c] for c in keys),
            neutral_deferred=sum(out[c]=="DEFER" for c in neutral),
            decisive_deferred=sum(out[c]=="DEFER" for c in decisive))
        details[lang]={c.rsplit("/",1)[0]:dict(gold=gold[c],relation=rel[c],level=lev[c],policy=out[c]) for c in keys}
    result=dict(observed_questions=len(rows),physical_calls=sum(c["physical_calls"] for c in costs.values()),
                languages=metrics,costs={k:dict(v) for k,v in costs.items()})
    check(result["physical_calls"]<=216,"total bound")
    check(final=={"kind":"summary","result":result},"independent metric parity")
    def correct(d):
        return d["policy"]==("DEFER" if d["gold"]=="N" else d["gold"])
    paired={}
    for lang in ("azure","en"):
        counts=Counter()
        for key,before in details["ru"].items():
            after=details[lang][key]
            check(before["gold"]==after["gold"],"paired gold")
            counts[(correct(before),correct(after))]+=1
        paired[lang]=dict(improved=counts[False,True],regressed=counts[True,False],
                          both_correct=counts[True,True],neither=counts[False,False])
    return dict(result=result,cases=details,ru_to=paired)


if __name__=="__main__":
    if len(sys.argv)!=1:
        raise SystemExit("independent.py does not accept arguments")
    archive=Path(__file__).resolve().parent
    print(json.dumps(audit((archive/"receipt.jsonl").read_bytes(),
                           (archive/"attempts.jsonl").read_bytes()),
                     sort_keys=True,indent=2))
