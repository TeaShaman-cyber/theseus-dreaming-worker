"""Reproduce the prospectively qualified repeat comparison."""
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import judge

FIELDS=("action_correct","coverage_complete","supported")


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def load(path):
    return json.loads(path.read_bytes())


def compare():
    oldraw=(HERE.parent/"blind-result.json").read_bytes()
    newraw=(HERE/"result.json").read_bytes()
    require(judge.sha(oldraw)=="f4a579d6180882298e6fa5c16c6a95f5f3682695beb0959b52e38866854a4e0f","historical identity")
    require(judge.sha(newraw)=="7b3be2a68007c45c452f4a059236366c31ec0f0504fbb50ddfecc57b2da8acec","repeat identity")
    admission=load(HERE/"admission.json")
    require(admission["source_sha"]=="2567bad7e937752e52177038ff1fe2019ac59624","prospective source")
    require(admission["model"]==judge.MODEL and admission["quota"]["remaining"]>=1
            and admission["pricing"]=={"prompt":"0","completion":"0"},"free admission")
    old,new=json.loads(oldraw),json.loads(newraw)
    for result in (old,new):
        require(result["request_sha"]==judge.sha(judge.wire()),"request identity")
        require(result["outcome"]=="COMPLETE" and result["done"] and result["finish"]=="stop"
                and result["observed_models"]==[judge.MODEL],"completion identity")
        require(result["final_sha"]==judge.sha(result["final_content"].encode()),"final identity")
        require(judge.parse(result["final_content"])["judgments"]==result["judgments"],"judgments")
    key=load(HERE.parent.parent/"20261204-refresh-compression-control/blind-key.json")
    first={(r["case"],r["id"]):r for r in old["judgments"]}
    counts={arm:dict(first=0,repeat=0,agree=0) for arm in ("baseline","full")}
    changes=[]
    scope_errors=0
    for r in new["judgments"]:
        k=(r["case"],r["id"])
        arm=key[k[0]][k[1]]
        a=first[k]
        x=all(a[f] for f in FIELDS)
        y=all(r[f] for f in FIELDS)
        counts[arm]["first"]+=x
        counts[arm]["repeat"]+=y
        counts[arm]["agree"]+=x==y
        for field in FIELDS:
            if a[field]!=r[field]:
                changes.append(dict(case=k[0],arm=arm,field=field,first=a[field],repeat=r[field]))
        if k[0]=="round5-scope" and a["action_correct"] and r["action_correct"]:
            scope_errors+=1
    return dict(status="COMPLETE",counts=counts,overall_agreement=sum(r["agree"] for r in counts.values()),
                changed_dimensions=changes,scope_error_reproduced=scope_errors)


if __name__=="__main__":
    print(json.dumps(compare(),sort_keys=True,indent=2))
