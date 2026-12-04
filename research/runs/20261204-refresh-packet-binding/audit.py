"""Reproduce the offline packet-custody diagnostic without model calls."""
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"evidence-workspace"))
import public_refresh_packet as p
import public_refresh_hosted as h


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def audit():
    old=HERE.parent/"20261203-hosted-refresh-utility/complete"
    raw=(old/"observations.json").read_bytes()
    grades=json.loads((old/"grades.json").read_bytes())
    require(h.digest(raw)==grades["observations_sha"],"observation identity")
    require(grades["rubric_sha"]==p.utility.RUBRIC_SHA,"rubric identity")
    cases={c["id"]:c for c in p.utility.roster()}
    rows=[]
    for x in json.loads(raw)["rows"]:
        r=x["original"]
        m,k=r["profile"],r["case"]
        c=cases[k]
        require(r["request_sha"]==h.digest(h.wire(m,c)),"request identity")
        require(h.digest(x["final_content"].encode())==x["final_sha256"],"final identity")
        require(x["projection"]["outcome"]=="COMPLETE" and not r["capture_truncated"],"completion")
        z=p.legacy_extract(c,x["final_content"],r["finish"])
        if z:
            fields=x["final_content"].strip().split("|")
            require(len(fields)==3 and z["action"]==fields[0].strip()
                    and z["claim"]==fields[1].strip()
                    and z["original_marker"]==fields[2].strip(),"lossless segmentation")
            require(z["support_status"]=="UNASSESSED" and "source_refs" not in z,"support boundary")
        rows.append(dict(profile=m,case=k,request_sha=r["request_sha"],final_sha=x["final_sha256"],
            extracted=z,content_correct=grades["models"][m][k]["content_correct"],
            strict_correct=grades["models"][m][k]["strict_correct"]))
    require([(r["profile"],r["case"]) for r in rows]==[(m,k) for m in h.PROFILES for k in cases],"roster")
    return dict(protocol="retrospective-packet-diagnostic-v1",observations_sha=h.digest(raw),
        grades_sha=h.digest((old/"grades.json").read_bytes()),rows=rows)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,ensure_ascii=False,indent=2))
