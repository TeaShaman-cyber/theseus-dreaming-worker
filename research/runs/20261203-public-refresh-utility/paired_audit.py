"""Audit journal identity, grades and paired prompt-revision cost accounting."""
import hashlib
import json
from pathlib import Path
from compare import HERE, route_inputs, u


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def audit(folder):
    data=(folder/"receipt.jsonl").read_bytes()
    h,*body=[json.loads(line) for line in data.splitlines()]
    footer=body.pop()
    result=u.verify(data)
    require(result["status"]=="COMPLETE" and result["result"]==footer["result"],"receipt")
    require(result==json.loads((folder/"summary.json").read_bytes()),"summary")
    j=[json.loads(line) for line in (folder/"attempts.jsonl").read_bytes().splitlines()]
    expected=[e for r in body for e in (
        dict(kind="start",case=r["case"],payload_sha=r["payload_sha"],preflight_tokens=r["preflight_tokens"]),
        dict(kind="result",row=r))]
    require(len(body)==11 and j==expected,"physical journal")
    grades=json.loads((folder/"grades.json").read_bytes())
    require(grades["receipt_sha"]==hashlib.sha256(data).hexdigest()
            and grades["rubric_sha"]==u.RUBRIC_SHA,"grade identity")
    scores=grades["cases"]
    rubric=u.rubric()
    rows=result["result"]["rows"]
    require(set(scores)==set(rubric)=={r["case"] for r in rows},"grade roster")
    for r in rows:
        k=r["case"]
        g=scores[k]
        require(type(g["correct"]) is bool and type(g["useful_update"]) is bool
                and isinstance(g["reason"],str) and bool(g["reason"]),"grade shape")
        require(g["useful_update"]==(g["correct"] and rubric[k]["action"]=="UPDATE"),"grade consistency")
        if g["correct"]:
            require(r["candidate"] is not None and r["candidate"]["action"]==rubric[k]["action"],"action")
    strategies={}
    for name,(actions,decision) in route_inputs().items():
        strategies[name]=dict(u.replay(rows,scores,actions,decision),
            missed_material=[c["id"] for c in u.roster() if c["gold"]=="REVIEW" and actions[c["id"]]=="REUSE"],
            skipped_cases=[k for k in actions if actions[k]=="REUSE"])
    # Independent aggregation over raw usage and journal rows, without replay().
    for name,(actions,decision) in route_inputs().items():
        kept=[r for r in body if actions[r["case"]]=="REVIEW"]
        expected_costs=dict(calls=len(kept),
            input_tokens=sum(r["response"]["usage"]["prompt_tokens"] for r in kept),
            output_tokens=sum(r["response"]["usage"]["completion_tokens"] for r in kept),
            latency_ns=sum(r["latency_ns"] for r in kept))
        a=strategies[name]
        require(a["downstream_costs"]==expected_costs,"cost replay")
        require(a["total_costs"]=={k:expected_costs[k]+decision[k] for k in decision},"total cost")
        require(a["useful_updates_retained"]==sum(scores[r["case"]]["useful_update"] for r in kept),"utility replay")
        require(a["useful_updates_lost"]==sum(g["useful_update"] for k,g in scores.items()
                    if actions[k]=="REUSE"),"lost utility")
    return dict(protocol=h["protocol"],source_sha=h["source_sha"],run_id=h["run_id"],
                status="COMPLETE",strategies=strategies)


def compare():
    v1=audit(HERE)
    original=json.loads((HERE/"comparison.json").read_bytes())
    require(original==dict(status=v1["status"],strategies=v1["strategies"]),"v1 parity")
    v2=audit(HERE/"revised-v2")
    require(v1["protocol"]=="public-refresh-utility-v1"
            and v2["protocol"]=="public-refresh-utility-v2","version")
    return dict(v1=v1,v2=v2)


if __name__=="__main__":
    print(json.dumps(compare(),sort_keys=True,indent=2))
