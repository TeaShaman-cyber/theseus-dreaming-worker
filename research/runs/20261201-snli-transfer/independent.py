"""Independent audit of external labels and raw paired model predictions."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

SAMPLE = Path(__file__).resolve().parents[2] / "evidence-workspace" / "snli" / "sample.json"
SAMPLE_SHA = "33719dab7922855345fa90526441c1828358ce692f1d3fcd1e1a54d02857a1a2"
LABELS = {0:"S", 1:"N", 2:"C"}
ARMS = ("original", "guarded")


def score(gold, predictions, rows):
    counts = Counter((g,predictions[k] or "X") for k,g in gold.items())
    metrics = {k:sum(r[k] for r in rows) for k in
               ("prompt_tokens","output_tokens","total_tokens","latency_ms")}
    metrics.update(calls=len(rows), correct=sum(counts[g,g] for g in LABELS.values()),
                   unresolved=sum(counts[g,"X"] for g in LABELS.values()),
                   contradiction_recall_count=counts["C","C"],
                   false_nonneutral=counts["N","S"]+counts["N","C"],
                   conflicts=0, predictions=predictions)
    confusion = {g:{p:n for (label,p),n in counts.items() if label==g}
                 for g in LABELS.values()}
    return metrics, confusion


def audit(data, sample):
    if len(data)>1024*1024 or hashlib.sha256(sample).hexdigest()!=SAMPLE_SHA:
        raise ValueError("input identity")
    gold = {f"snli-{r['row']}":LABELS[r["label"]] for r in json.loads(sample)}
    assert Counter(gold.values())=={"S":10,"N":10,"C":10}
    header,*rows,terminal = [json.loads(line) for line in data.splitlines()]
    assert header["protocol"]=="snli-transfer-v1" and header["sample_sha"]==SAMPLE_SHA
    assert terminal["kind"]=="summary"
    expected=[(k,a) for i,k in enumerate(gold) for a in ARMS[i%2:]+ARMS[:i%2]]
    assert [(r["case"],r["arm"]) for r in rows]==expected
    for r in rows:
        assert (r["kind"],r["status"],r["model"],r["finish"],r["error"])==("attempt",200,"phi4-mini-q4","stop",None)
        assert r["prompt_tokens"]==r["preflight_tokens"] and r["prompt_tokens"]+r["output_tokens"]==r["total_tokens"]
        assert r["raw"] in ("S","C","N","X")
    output={}
    correct={}
    for arm in ARMS:
        selected=[r for r in rows if r["arm"]==arm]
        predicted={r["case"]:None if r["raw"]=="X" else r["raw"] for r in selected}
        metrics,confusion=score(gold,predicted,selected)
        assert metrics==terminal["result"][arm]
        correct[arm]={k for k,g in gold.items() if predicted[k]==g}
        output[arm]=dict(metrics,confusion=confusion)
    original,guarded=(correct[a] for a in ARMS)
    matched=dict(cases=len(gold),original_correct=len(original),guarded_correct=len(guarded),
                 both_correct=len(original&guarded),original_only=len(original-guarded),
                 guarded_only=len(guarded-original))
    assert matched==terminal["result"]["matched"]
    output["matched"]=matched
    return output


if __name__=="__main__":
    print(json.dumps(audit(sys.stdin.buffer.read(1024*1024+1),SAMPLE.read_bytes()),
                     indent=2,sort_keys=True))
