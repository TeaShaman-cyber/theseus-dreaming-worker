"""Reproduce packet protocol accounting; no inference or support promotion."""
import json
from pathlib import Path
import sys

from audit import HERE, audit, h, p, require
sys.path.insert(0,str(HERE.parent/"20261203-public-refresh-utility"))
from compare import route_inputs


def compare():
    plan_bytes=(HERE/"plan.json").read_bytes()
    plan=json.loads(plan_bytes)
    raw=(HERE/"observations.json").read_bytes()
    obs=json.loads(raw)
    marks=json.loads((HERE/"grades.json").read_bytes())
    require(obs["plan_sha"]==h.digest(plan_bytes),"plan hash")
    require(marks["observations_sha"]==h.digest(raw),"observation hash")
    require(plan["rubric_sha"]==obs["rubric_sha"]==marks["rubric_sha"]==p.utility.RUBRIC_SHA,"rubric")
    cases={c["id"]:c for c in p.utility.roster()}
    expected=[dict(profile=m,case=k,request_sha=h.digest(h.wire(m,c,protocol=p.PROTOCOL)))
              for m in h.PROFILES for k,c in cases.items()]
    require(plan["requests"]==expected,"plan roster")
    old=audit()
    require(old==json.loads((HERE/"retrospective.json").read_bytes()),"retrospective parity")
    old_path=HERE.parent/"20261203-hosted-refresh-utility/complete/observations.json"
    old_rows={(x["original"]["profile"],x["original"]["case"]):x["original"]
              for x in json.loads(old_path.read_bytes())["rows"]}
    actual=[]
    results={}
    for m in h.PROFILES:
        rows=[x for x in obs["rows"] if x["original"]["profile"]==m]
        complete=[]
        grades={}
        for x in rows:
            r=x["original"]
            k=r["case"]
            actual.append(dict(profile=m,case=k,request_sha=r["request_sha"]))
            g=marks["models"][m][k]
            require(r["proposal_protocol"]==p.PROTOCOL,"protocol")
            if r["outcome"]!="COMPLETE":
                require(r["outcome"]=="RATE_LIMITED" and r["http"]==429
                        and r["usage"] is None and r["candidate"] is None
                        and x["final_content"] is None and x["final_sha256"] is None
                        and g["content_correct"] is None
                        and g["format_and_content_correct"] is None,"unobserved quality")
                continue
            require(r["http"]==200 and r["finish"]=="stop" and not r["capture_truncated"],"completion")
            require(h.digest(x["final_content"].encode())==x["final_sha256"],"final hash")
            require(r["candidate"]==p.parse(cases[k],x["final_content"],r["finish"]),"projection")
            require(type(g["content_correct"]) is bool and
                    g["format_and_content_correct"]==(g["content_correct"] and r["candidate"] is not None),"grade")
            if g["content_correct"]:
                require(x["final_content"].split("|",1)[0].strip()==p.utility.rubric()[k]["action"],"action")
            u=r["usage"]
            require(u["prompt_tokens"]+u["completion_tokens"]==u["total_tokens"],"usage")
            require(0<=r["reasoning_tokens"]<=u["completion_tokens"],"reasoning")
            complete.append(dict(case=k,costs=dict(calls=1,input_tokens=u["prompt_tokens"],
                output_tokens=u["completion_tokens"],latency_ns=r["latency_ns"])))
            grades[k]=dict(correct=g["format_and_content_correct"],
                useful_update=g["format_and_content_correct"] and cases[k]["gold"]=="REVIEW")
        counts=dict(attempted=len(rows),completed=len(complete),
            format_correct=sum(x["original"]["candidate"] is not None for x in rows),
            content_correct=sum(g["content_correct"] is True for g in marks["models"][m].values()),
            format_and_content_correct=sum(g["correct"] for g in grades.values()),
            useful_updates=sum(g["useful_update"] for g in grades.values()),
            reasoning_tokens=sum(x["original"]["reasoning_tokens"] for x in rows if x["original"]["outcome"]=="COMPLETE"),
            complete_costs={key:sum(r["costs"][key] for r in complete) for key in ("calls","input_tokens","output_tokens","latency_ns")},
            attempt_latency_ns=sum(x["original"]["latency_ns"] for x in rows),
            old_matched_latency_ns=sum(old_rows[(m,r["case"])]["latency_ns"] for r in complete),
            old_matched_reasoning_tokens=sum(old_rows[(m,r["case"])]["reasoning_tokens"] for r in complete))
        counts["status"]="COMPLETE" if len(complete)==len(cases) else "PARTIAL"
        counts["replay"]=None
        if counts["status"]=="COMPLETE":
            counts["replay"]={}
            for name,(actions,cost) in route_inputs().items():
                a=p.utility.replay(complete,grades,actions,cost)
                a["missed_material"]=[k for k,c in cases.items() if c["gold"]=="REVIEW" and actions[k]=="REUSE"]
                counts["replay"][name]=a
        results[m]=counts
    require(actual==expected,"attempt roster")
    return dict(status="COMPLETE" if all(r["status"]=="COMPLETE" for r in results.values()) else "PARTIAL",
        models=results)


if __name__=="__main__":
    print(json.dumps(compare(),sort_keys=True,indent=2))
