"""Reproduce the fresh transfer comparison from preserved evidence."""
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"evidence-workspace"))
import fresh_public_refresh as f
import public_refresh_hosted as h
import public_refresh_utility as u


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def compare():
    receipt=(HERE/"receipt.jsonl").read_bytes()
    router=f.verify(receipt)
    require(router==json.loads((HERE/"summary.json").read_bytes()),"router replay")
    require(router["result"]["status"]=="COMPLETE","router coverage")
    require(router["header"]["source_sha"]=="e961e788575b12598fd466f7b9682e997e410419","router source")
    plan_bytes=(HERE/"downstream-plan.json").read_bytes()
    plan=json.loads(plan_bytes)
    require(plan["clef_receipt_sha"]==f.digest(receipt),"router identity")
    require(plan["fixture_sha"]==f.FIXTURE_SHA and plan["sources_sha"]==f.SOURCES_SHA
            and plan["cases_sha"]==f.CASES_SHA and plan["protocol"]==h.packet.FRESH_PROTOCOL
            and plan["profile"]=="super","fixture identity")
    raw=(HERE/"observations.json").read_bytes()
    obs=json.loads(raw)
    marks=json.loads((HERE/"grades.json").read_bytes())
    require(obs["plan_sha"]==f.digest(plan_bytes),"downstream plan")
    require(marks["observations_sha"]==f.digest(raw),"grade identity")
    cases=f.residual()
    expected=[dict(case=c["id"],request_sha=h.digest(h.wire("super",c,protocol=h.packet.FRESH_PROTOCOL))) for c in cases]
    require(plan["requests"]==expected,"planned request identity")
    require(len(obs["rows"])==len(cases)==10,"downstream coverage")
    rows=[]
    grades={}
    reasoning=0
    for c,x,entry in zip(cases,obs["rows"],expected,strict=True):
        r=x["original"]
        k=c["id"]
        require(r["case"]==k and r["request_sha"]==entry["request_sha"],"request")
        require(r["outcome"]=="COMPLETE" and r["http"]==200 and r["finish"]=="stop"
                and r["stream_done"] and not r["capture_truncated"],"completion")
        require(r["proposal_protocol"]==h.packet.FRESH_PROTOCOL
                and r["source_sha"]=="b01ec9da7ca4ba3e9e57b6b03bdef519f4b38990"
                and r["profile"]=="super","protocol and source")
        require(x["final_sha256"]==f.digest(x["final_content"].encode()),"final identity")
        require(r["candidate"]==h.packet.parse(c,x["final_content"],"stop",protocol=h.packet.FRESH_PROTOCOL),"packet")
        g=marks["cases"][k]
        require(type(g["correct"]) is bool and g["reason"],"grade")
        if g["correct"]:
            require(r["candidate"] is not None and r["candidate"]["action"]==c["expected_action"],"action")
        grades[k]=dict(correct=g["correct"],useful_update=g["correct"] and c["gold"]=="REVIEW")
        usage=r["usage"]
        require(usage["total_tokens"]==usage["prompt_tokens"]+usage["completion_tokens"],"usage")
        require(0<=r["reasoning_tokens"]<=usage["completion_tokens"],"reasoning")
        reasoning+=r["reasoning_tokens"]
        rows.append(dict(case=k,costs=dict(calls=1,input_tokens=usage["prompt_tokens"],
            output_tokens=usage["completion_tokens"],latency_ns=r["latency_ns"])))
    require(set(grades)==set(marks["cases"]),"grade roster")
    a=router["result"]
    choices={k:r["action"] for k,r in a["outcomes"]["per_case"].items() if k in grades}
    zero=dict(calls=0,input_tokens=0,output_tokens=0,latency_ns=0)
    cost=dict(calls=a["observed_calls"],input_tokens=a["input_tokens"],output_tokens=0,latency_ns=a["latency_ns"])
    exact=u.replay(rows,grades,{k:"REVIEW" for k in grades},zero)
    clef=u.replay(rows,grades,choices,cost)
    kept=[r for r in rows if choices[r["case"]]=="REVIEW"]
    require(clef["downstream_costs"]=={k:sum(r["costs"][k] for r in kept) for k in zero},"cost replay")
    require(clef["total_costs"]=={k:sum(r["costs"][k] for r in kept)+cost[k] for k in zero},"combined costs")
    require(clef["useful_updates_retained"]==sum(grades[r["case"]]["useful_update"] for r in kept),"utility replay")
    return dict(status="COMPLETE",router=a,downstream=dict(observed=10,
        format_correct=sum(x["original"]["candidate"] is not None for x in obs["rows"]),
        rubric_correct=sum(g["correct"] for g in grades.values()),reasoning_tokens=reasoning,
        observed_model_ids=sorted({m for x in obs["rows"] for m in x["original"]["observed_models"]})),
        strategies=dict(exact=exact,clef=clef),
        skipped_cases=[k for k in choices if choices[k]=="REUSE"])


if __name__=="__main__":
    print(json.dumps(compare(),sort_keys=True,indent=2))
