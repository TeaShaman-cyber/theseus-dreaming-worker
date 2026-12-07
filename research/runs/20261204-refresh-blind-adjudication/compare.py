"""Reconcile frozen blind ratings without replacing the original rubric."""
import json
from pathlib import Path
import judge

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"20261204-refresh-compression-control"

def load(p):
    return json.loads(p.read_bytes())

def require(ok,reason):
    if not ok:
        raise ValueError(reason)

def compare():
    raw=(HERE/"blind-result.json").read_bytes()
    require(judge.sha(raw)=="f4a579d6180882298e6fa5c16c6a95f5f3682695beb0959b52e38866854a4e0f","frozen blind assessment")
    d=json.loads(raw)
    require(d["outcome"]=="COMPLETE" and d["done"] and d["finish"]=="stop","completion")
    require(d["request_sha"]==judge.sha(judge.wire()),"request identity")
    require(d["final_sha"]==judge.sha(d["final_content"].encode()),"final identity")
    require(judge.parse(d["final_content"])["judgments"]==d["judgments"],"judgment replay")
    key=load(OLD/"blind-key.json")
    old=load(OLD/"comparison.json")
    grades={c["case"]:c for c in old["changes"]}
    rows=[]
    for r in d["judgments"]:
        k=r["case"]; arm=key[k][r["id"]]
        author=grades[k][arm+"_content"]
        model=all(r[v] for v in ("action_correct","coverage_complete","supported"))
        rows.append(dict(case=k,arm=arm,author=author,judge=model,
                         action_correct=r["action_correct"],coverage_complete=r["coverage_complete"],
                         supported=r["supported"],agree=author==model,
                         both=author and model,
                         both_with_format=grades[k][arm+"_both"] and model))
    result={}
    for arm in ("baseline","full"):
        rs=[r for r in rows if r["arm"]==arm]
        require(len(rs)==10,"arm coverage")
        result[arm]={k:sum(r[k] for r in rs) for k in ("author","judge","agree","both","both_with_format","action_correct","coverage_complete","supported")}
    return dict(status="COMPLETE",counts=result,rows=rows,
        disagreements=[r for r in rows if not r["agree"]],
        caution="Different criteria; agreement is not correctness. Source quotation existence is not entailment. Scope error round5-scope accepted by judge in both arms.")

if __name__=="__main__":
    print(json.dumps(compare(),sort_keys=True,indent=2))
