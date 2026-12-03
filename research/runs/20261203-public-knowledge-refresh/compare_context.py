"""Audit unchanged requests and outcomes with native context settings."""
import json
from independent import HERE, audit, lines, require, decision

def compare(backend):
    old=HERE/"complete-v2"/backend
    new=HERE/"native-v3"/backend
    a,b=(audit(p,backend) for p in (old,new))
    require(a["status"]==b["status"]=="COMPLETE","complete paired runs")
    h1,*r1=lines(old/"receipt.jsonl")
    h2,*r2=lines(new/"receipt.jsonl")
    require(h2["protocol"]=="public-knowledge-refresh-v3" and
            h2["harness_request_limit"] is None,"native protocol")
    require((old/"model-files.sha256").read_bytes()==(new/"model-files.sha256").read_bytes(),"model file parity")
    rows=[]
    for x,y in zip(r1[:-1],r2[:-1],strict=True):
        require(x["case"]==y["case"] and x["kind"]==y["kind"],"case identity")
        if x["kind"]=="deterministic":
            require(x==y,"exact replay")
            continue
        require(x["request_sha"]==y["request_sha"],"request parity")
        if backend=="tdecision":
            require(x["prompt_ids"]==y["prompt_ids"],"prompt token parity")
            p,q=x["answer"]["probabilities"],y["answer"]["probabilities"]
            n,m=len(x["prompt_ids"]),len(y["prompt_ids"])
        else:
            p,q=(z["response"]["answers"]["refresh"]["probabilities"] for z in (x,y))
            n,m=(z["response"]["usage"]["input_tokens"] for z in (x,y))
        require(n==m,"input token count parity")
        rows.append(dict(case=x["case"],input_tokens=n,
                         before=decision(x,backend),after=decision(y,backend),
                         max_probability_delta=max(abs(p[k]-q[k]) for k in p)))
    require(len(rows)==11,"paired logical decisions")
    return dict(native_limit=h2["max_tokens"],previous_limit=h1["max_tokens"],
                matched_requests=len(rows),changed_choices=sum(r["before"]!=r["after"] for r in rows),
                max_probability_delta=max(r["max_probability_delta"] for r in rows),
                previous=a,native=b,pairs=rows)

if __name__=="__main__":
    print(json.dumps({b:compare(b) for b in ("hindsight","tdecision")},sort_keys=True,indent=2))
