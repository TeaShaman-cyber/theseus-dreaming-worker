"""Independent packet sufficiency replay; fixed public archives only."""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/"20261202-tdecision"
FRESH=HERE.parents[1]/"evidence-workspace"/"tdecision_packet_fixture.json"
B1=HERE.parent/"20261203-tdecision-pairs"/"audit.json"
LABELS=("FULL","PARTIAL","NONE")
ARMS=("recall","hybrid","hybrid_cross")
PINS=(
    "4cb0022b929d35ec13ae0dd6c86d66c7e7fe850270332b2205ee78d257739f77",
    "472a0459cadc025ced26fbea156eda986c3de414718e61180d54ebbbb0535b93",
    "86fb58f1a8c67f760affbf5a59121aac7b4e162c8e38251fb77b5e78b9324bb8",
)


def require(ok,why):
    if not ok:
        raise ValueError(why)


def checked(raw,sha):
    require(hashlib.sha256(raw).hexdigest()==sha,"input hash")
    return json.loads(raw)


def expected_packets(retrieval,fresh):
    out=[]
    rows=[r for r in retrieval["results"] if r["query"]!="exact"]
    for i,r in enumerate(rows):
        for arm in ARMS[i%3:]+ARMS[:i%3]:
            ids=r["orders"][arm][:5]
            overlap=len(set(ids).intersection(r["gold"]))
            out.append((r["query"],arm,r["lang"],("NONE","PARTIAL","FULL")[overlap],not ids))
    out.extend((p["query"],p["arm"],p["language"],p["gold"],not p["texts"]) for p in fresh)
    require(len(out)==75 and len({p[:2] for p in out})==75,"packet roster")
    return out


def decision(r,empty):
    if empty:
        require(r["kind"]=="deterministic" and r["decision"]=="NONE"
                and r["reason"]=="empty-packet" and "attempts" not in r,"empty bypass")
        return "NONE"
    require(r["kind"]=="model" and len(r["attempts"]) in (1,2),"call bound")
    ids=r["label_ids"]
    scores={i:v for v,i in r["attempts"][-1]["scores"]}
    require(len(ids)==len(set(ids))==len(scores)==3 and set(ids)==set(scores),"readout identity")
    raw=[math.exp(scores[i]) for i in ids]
    mass=sum(raw)
    require(0<mass<=1+1e-6,"mass")
    ans=r["answer"]
    require(set(ans["probabilities"])==set(LABELS),"probability keys")
    for label,v in zip(LABELS,raw,strict=True):
        require(math.isclose(ans["probabilities"][label],v/mass,abs_tol=1e-6),"probability")
    require(math.isclose(ans["x_label_mass"],mass,rel_tol=1e-6,abs_tol=1e-12),"label mass")
    best=[label for label,i in zip(LABELS,ids,strict=True) if scores[i]==max(scores.values())]
    require(ans["choice"] in best,"winner")
    return best[0] if len(best)==1 else "DEFER"


def journal_for(r):
    ident={k:r[k] for k in ("query","arm","request_sha","prompt_sha")}
    return [record for a in r["attempts"] for record in
            (dict(kind="start",**ident,n_probs=a["n_probs"]),dict(kind="result",**ident,attempt=a))]


def aggregate(records):
    matrix=Counter({f"{g}->{p}":0 for g in LABELS for p in (*LABELS,"DEFER")})
    matrix.update(f"{p[3]}->{key}" for p,r,key in records)
    calls=[a for _,r,_ in records for a in r.get("attempts",[])]
    return dict(confusion=dict(matrix),physical_calls=len(calls),
        input_tokens=sum(a["tokens_evaluated"] for a in calls),
        output_tokens=sum(a["tokens_predicted"] for a in calls),
        latency_ns=sum(a["latency_ns"] for a in calls))


def binary_counts(gold_and_full):
    return dict(Counter(("TP" if full else "FN") if gold=="FULL" else ("FP" if full else "TN")
                        for gold,full in gold_and_full))


def audit(data,journal,retrieval,fresh,b1):
    retrieval,fresh,b1=(checked(raw,sha) for raw,sha in zip((retrieval,fresh,b1),PINS,strict=True))
    head,*rows,final=[json.loads(line) for line in data.splitlines()]
    require(head["protocol"]=="tdecision-packets-v1" and head["retrieval_sha"]==PINS[0]
            and head["fresh_sha"]==PINS[1],"protocol identity")
    packets=expected_packets(retrieval,fresh)
    require([(r["query"],r["arm"]) for r in rows]==[p[:2] for p in packets],"complete roster")
    records=[(p,r,decision(r,p[4])) for p,r in zip(packets,rows,strict=True)]
    neural=[r for p,r,_ in records if not p[4]]
    require([json.loads(line) for line in journal.splitlines()]==
            [j for r in neural for j in journal_for(r)],"journal parity")
    old=[x for x in records if x[0][1]!="fresh"]
    new=[x for x in records if x[0][1]=="fresh"]
    cohorts={"retrospective":aggregate(old),"fresh":aggregate(new)}
    arms={arm:aggregate([x for x in records if x[0][1]==arm]) for arm in (*ARMS,"fresh")}
    languages={lang:aggregate([x for x in records if x[0][2]==lang]) for lang in ("en","ru","control")}
    by={}
    for p,r,key in records:
        by.setdefault(p[0],{})[p[1]]=dict(gold=p[3],decision=key)
    count=sum(v["physical_calls"] for v in cohorts.values())
    require(len(neural)==67 and count<=134,"bounds")
    result=dict(observed_packets=75,deterministic_none=8,physical_calls=count,
                cohorts=cohorts,arms=arms,languages=languages,per_case=by)
    require(final==dict(kind="summary",result=result),"independent summary parity")
    prev=b1["result"]["per_case"]
    binary={
        "B1_pair_non_defer":binary_counts((p[3],prev[p[0]][p[1]]["decision"]!="DEFER") for p,_,_ in old),
        "B2_full":binary_counts((p[3],key=="FULL") for p,_,key in old),
        "B2_fresh_full":binary_counts((p[3],key=="FULL") for p,_,key in new),
        "always_nonfull_historical":binary_counts((p[3],False) for p,_,_ in old),
        "always_nonfull_fresh":binary_counts((p[3],False) for p,_,_ in new),
    }
    return dict(result=result,binary=binary,
                fresh_languages={lang:aggregate([x for x in new if x[0][2]==lang]) for lang in ("en","ru")},
                retries=sum(len(r["attempts"])==2 for r in neural),
                median_label_mass=statistics.median(r["answer"]["x_label_mass"] for r in neural))


if __name__=="__main__":
    if len(sys.argv)!=1:
        raise SystemExit("independent.py does not accept arguments")
    print(json.dumps(audit((HERE/"receipt.jsonl").read_bytes(),(HERE/"attempts.jsonl").read_bytes(),
        (SOURCE/"ss-retrieval.json").read_bytes(),FRESH.read_bytes(),B1.read_bytes()),sort_keys=True,indent=2))
