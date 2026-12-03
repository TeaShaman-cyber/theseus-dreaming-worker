"""Reproduce the accounting using exact frozen decisions and scored outputs."""
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"evidence-workspace"))
import public_refresh_utility as u
import clef_refresh

PINS={
    "hindsight":"1a13a4f807a45351762583c915ea0b87d8294efb6fc24e86b063b88bf8d22fab",
    "tdecision":"3a48b047e01af9371e7a81be4003e728711a126e81e592094b29e4b0a971bd6a",
    "clef":"180cedad10278b7d5ac9c31b3ee414224bed455b86842d35dc159be2d03fe746",
}
ZERO=dict(calls=0,input_tokens=0,output_tokens=0,latency_ns=0)


def verified(path,key,verifier):
    raw=path.read_bytes()
    if u.cpu.digest(raw)!=PINS[key]:
        raise ValueError("router receipt identity")
    v=verifier(raw)
    if v["status"]!="COMPLETE":
        raise ValueError("router incomplete")
    return v["result"]


def route_inputs():
    root=HERE.parent
    cases=u.roster()
    out={"exact":({c["id"]:"REVIEW" for c in cases},ZERO),
         "oracle":({c["id"]:c["gold"] for c in cases},ZERO)}
    for m in ("hindsight","tdecision"):
        r=verified(root/"20261203-public-knowledge-refresh/native-v3"/m/"receipt.jsonl",
                   m,lambda raw:u.refresh.verify(raw,m))
        out[m]=({c["id"]:r["outcomes"]["per_case"][c["id"]]["action"] for c in cases},
                dict(calls=r["physical_calls"],**{k:r[k] for k in ZERO if k!="calls"}))
    r=verified(root/"20261203-clef-refresh/receipt.jsonl","clef",clef_refresh.verify)
    for m,v in r["models"].items():
        out[m]=({c["id"]:v["outcomes"]["per_case"][c["id"]]["action"] for c in cases},
                dict(calls=v["calls"],input_tokens=v["input_tokens"],output_tokens=0,latency_ns=v["latency_ns"]))
    return out


def compare():
    v=u.verify((HERE/"receipt.jsonl").read_bytes())
    if v["status"]!="COMPLETE":
        raise ValueError("incomplete generative experiment")
    rows=v["result"]["rows"]
    scores=json.loads((HERE/"grades.json").read_bytes())
    if scores["receipt_sha"]!=u.cpu.digest((HERE/"receipt.jsonl").read_bytes()) or scores["rubric_sha"]!=u.RUBRIC_SHA:
        raise ValueError("grade identity")
    grades=scores["cases"]
    rubric=u.rubric()
    for r in rows:
        k=r["case"]
        g=grades[k]
        if (type(g["correct"]) is not bool or type(g["useful_update"]) is not bool
                or not g["reason"] or g["useful_update"]!=(g["correct"] and rubric[k]["action"]=="UPDATE")
                or (g["correct"] and (r["candidate"] is None or r["candidate"]["action"]!=rubric[k]["action"]))):
            raise ValueError("grade inconsistency")
    result={}
    for m,(actions,cost) in route_inputs().items():
        result[m]=dict(u.replay(rows,grades,actions,cost),
            missed_material=[c["id"] for c in u.roster() if c["gold"]=="REVIEW" and actions[c["id"]]=="REUSE"],
            skipped_cases=[k for k in actions if actions[k]=="REUSE"])
    return dict(status="COMPLETE",strategies=result)


if __name__=="__main__":
    print(json.dumps(compare(),sort_keys=True,indent=2))
