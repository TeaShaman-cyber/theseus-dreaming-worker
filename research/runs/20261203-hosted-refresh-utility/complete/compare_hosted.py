"""Audit the archived projection and replay frozen routes without inference."""
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"20261203-public-refresh-utility"))
from compare import route_inputs, u
import public_refresh_hosted as h


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def compare():
    plan_bytes=(HERE.parent/"plan.json").read_bytes()
    plan=json.loads(plan_bytes)
    raw=(HERE/"observations.json").read_bytes()
    observations=json.loads(raw)
    grades=json.loads((HERE/"grades.json").read_bytes())
    require(observations["plan_sha"]==h.digest(plan_bytes),"plan identity")
    require(grades["observations_sha"]==h.digest(raw),"observation identity")
    require(observations["rubric_sha"]==grades["rubric_sha"]==u.RUBRIC_SHA,"rubric identity")
    cases={c["id"]:c for c in u.roster()}
    expected=[(r["profile"],r["case"],r["request_sha"]) for r in plan["requests"]]
    require(len(expected)==22 and len(set(expected))==22,"planned roster")
    actual=[]
    data={m:[] for m in h.PROFILES}
    for x in observations["rows"]:
        r=x["original"]
        m,k=r["profile"],r["case"]
        c=cases[k]
        actual.append((m,k,r["request_sha"]))
        require(r["request_sha"]==h.digest(h.wire(m,c)),"request hash")
        require(x["final_sha256"]==h.digest(x["final_content"].encode()),"final identity")
        require(x["projection"]["outcome"]=="COMPLETE" and not r["capture_truncated"],"completion")
        require(x["projection"]["candidate"]==u.parse(c,x["final_content"],r["finish"]),"strict projection")
        require(x["completion_evidence"] in ("SSE_DONE","NOUS_STOP_USAGE_EOF"),"terminal evidence")
        require(r["http"]==200 and r["finish"]=="stop","provider terminal")
        require(r["usage"]["prompt_tokens"]+r["usage"]["completion_tokens"]==r["usage"]["total_tokens"],"usage")
        require(0<=r["reasoning_tokens"]<=r["usage"]["completion_tokens"],"reasoning count")
        g=grades["models"][m][k]
        require(type(g["content_correct"]) is bool and type(g["strict_correct"]) is bool and g["reason"],"grade shape")
        require(g["strict_correct"]==(g["content_correct"] and x["projection"]["candidate"] is not None),"strict grade")
        if g["content_correct"]:
            require(x["final_content"].strip().split("|",1)[0].strip()==u.rubric()[k]["action"],"action")
        data[m].append(dict(case=k,costs=dict(calls=1,input_tokens=r["usage"]["prompt_tokens"],
            output_tokens=r["usage"]["completion_tokens"],latency_ns=r["latency_ns"])))
    require(actual==expected,"exact roster")
    routes=route_inputs()
    result={}
    for m,rows in data.items():
        rr=[x for x in observations["rows"] if x["original"]["profile"]==m]
        result[m]=dict(observed=len(rows),strict_format=sum(x["projection"]["candidate"] is not None for x in rr),
            reasoning_tokens=sum(x["original"]["reasoning_tokens"] for x in rr),
            over_40_seconds=sum(x["original"]["latency_ns"]>40_000_000_000 for x in rr),
            observed_model_ids=sorted({i for x in rr for i in x["projection"]["observed_models"]}),
            evaluations={})
        for criterion in ("strict_correct","content_correct"):
            marks={k:dict(correct=g[criterion],useful_update=g[criterion] and u.rubric()[k]["action"]=="UPDATE")
                   for k,g in grades["models"][m].items()}
            evaluations={}
            for name,(actions,cost) in routes.items():
                a=u.replay(rows,marks,actions,cost)
                a["missed_material"]=[k for k,c in cases.items() if c["gold"]=="REVIEW" and actions[k]=="REUSE"]
                a["skipped_cases"]=[k for k in actions if actions[k]=="REUSE"]
                evaluations[name]=a
            result[m]["evaluations"][criterion]=evaluations
    return dict(status="COMPLETE",models=result)


if __name__=="__main__":
    print(json.dumps(compare(),sort_keys=True,indent=2))
