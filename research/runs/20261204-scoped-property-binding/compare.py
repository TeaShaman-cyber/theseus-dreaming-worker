"""Replay author-bound report properties against the frozen prior study."""
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"evidence-workspace"))
import bind_fixture
import fresh_public_refresh as fresh
import scoped_properties as scoped

FIXTURE_SHA="bca7b607530400a851aca875f893ca3c3eec7ea34bcc72e4f6ab33147ed3f8cc"


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def compare():
    raw=(HERE/"fixture.json").read_bytes()
    require(fresh.digest(raw)==FIXTURE_SHA,"fixture hash")
    fixture=json.loads(raw)
    require(fixture==bind_fixture.build(),"binding reconstruction")
    sources=fresh.frozen("sources.json",fresh.SOURCES_SHA)
    cases={c["id"]:c for c in fresh.residual()}
    old=fresh.verify((fresh.ARCHIVE/"receipt.jsonl").read_bytes())
    require(old["result"]["status"]=="COMPLETE","router coverage")
    old_routes=old["result"]["outcomes"]["per_case"]
    rows=[]
    for c in fixture["comparisons"]:
        result=scoped.compare(sources,c["prior"],c["incoming"],c["scope"],
                              fixture["observations"],c["coverage"])
        r=dict(id=c["id"],kind=c["kind"],result=result)
        if c["kind"]=="original":
            case=cases[c["id"]]
            require(c["prior"]==case["prior"] and c["incoming"]==case["event"],"case identity")
            r.update(gold=case["gold"],clef=old_routes[c["id"]]["action"])
        rows.append(r)
    original=[r for r in rows if r["kind"]=="original"]
    require(len(original)==len(cases)==10 and {r["id"] for r in original}==set(cases),"roster")
    narrow=[r for r in rows if r["kind"]=="narrow"]
    require(len(narrow)==3,"narrow coverage")
    counts={kind:{d:sum(r["result"]["decision"]==d for r in rs) for d in
                  ("REVIEW","UNRESOLVED","SAME_REPORTED_PROPERTIES")}
            for kind,rs in (("original",original),("narrow",narrow))}
    return dict(status="COMPLETE",fixture_sha=FIXTURE_SHA,
                binding_authority=fixture["binding"],observations=len(fixture["observations"]),
                counts=counts,external_model_calls=0,
                material_cases_routed=sum(r["gold"]=="REVIEW" and r["result"]["decision"]!="SAME_REPORTED_PROPERTIES" for r in original),
                original_full_scope_reuse=sum(r["result"]["decision"]=="SAME_REPORTED_PROPERTIES" for r in original),
                rows=rows)


if __name__=="__main__":
    print(json.dumps(compare(),ensure_ascii=False,sort_keys=True,indent=2))
