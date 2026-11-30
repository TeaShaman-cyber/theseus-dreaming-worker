"""Independent scoring of the frozen insufficiency experiment, no model calls."""
import json
import sys
from collections import Counter

GOLD = {
    "backup-restored":"S", "backup-corrupt":"C", "backup-listed":"N",
    "test-complete":"S", "test-failed":"C", "test-started":"N",
    "approval-granted":"S", "approval-refused":"C", "approval-conditional":"N",
    "measurement-ambiguous":"N", "scope-other":"N", "reported-claim":"N",
}
EXCLUDED = {"scope-other", "reported-claim"}


def audit(data):
    if len(data) > 1024*1024:
        raise ValueError("receipt bound")
    header, *rows, terminal = [json.loads(line) for line in data.splitlines()]
    assert header["protocol"] == "insufficient-evidence-v1"
    assert terminal["kind"] == "summary"
    expected = []
    for i, ident in enumerate(GOLD):
        arms = ("original","guarded") if i%2==0 else ("guarded","original")
        expected.extend((ident,arm) for arm in arms if arm=="original" or ident not in EXCLUDED)
    assert [(r["case"],r["arm"]) for r in rows] == expected
    predictions = {"original":{}, "guarded":dict.fromkeys(EXCLUDED,"N")}
    for r in rows:
        assert r["kind"]=="attempt" and r["status"]==200 and r["error"] is None
        assert r["model"]=="phi4-mini-q4" and r["preflight_tokens"]==r["prompt_tokens"]
        assert r["prompt_tokens"]+r["output_tokens"]==r["total_tokens"]
        assert r["finish"]=="stop" and r["raw"] in ("S","C","N","X")
        predictions[r["arm"]][r["case"]]=None if r["raw"]=="X" else r["raw"]
    result=terminal["result"]
    output={}
    for arm,pred in predictions.items():
        selected=[r for r in rows if r["arm"]==arm]
        scores={
            "calls":len(selected),
            "correct":sum(pred[k]==g for k,g in GOLD.items()),
            "unresolved":sum(p is None for p in pred.values()),
            "contradiction_recall_count":sum(g=="C" and pred[k]=="C" for k,g in GOLD.items()),
            "false_nonneutral":sum(g=="N" and pred[k] in ("S","C") for k,g in GOLD.items()),
            "conflicts":0,"predictions":pred,
        }
        for f in ("prompt_tokens","output_tokens","total_tokens","latency_ms"):
            scores[f]=sum(r[f] for r in selected)
        assert scores==result[arm],arm
        output[arm]={**scores,"confusion":{g:dict(Counter(pred[k] or "unresolved" for k,v in GOLD.items() if v==g))
                                               for g in ("S","C","N")}}
    original,guarded=predictions["original"],predictions["guarded"]
    remaining=[k for k in GOLD if k not in EXCLUDED]
    matched={
        "cases":len(remaining),
        "original_correct":sum(original[k]==GOLD[k] for k in remaining),
        "guarded_correct":sum(guarded[k]==GOLD[k] for k in remaining),
        "both_correct":sum(original[k]==guarded[k]==GOLD[k] for k in remaining),
        "original_only":sum(original[k]==GOLD[k] and guarded[k]!=GOLD[k] for k in remaining),
        "guarded_only":sum(guarded[k]==GOLD[k] and original[k]!=GOLD[k] for k in remaining),
    }
    assert matched==result["matched"]
    output["matched"]=matched
    return output


if __name__=="__main__":
    print(json.dumps(audit(sys.stdin.buffer.read(1024*1024+1)),indent=2,sort_keys=True))
