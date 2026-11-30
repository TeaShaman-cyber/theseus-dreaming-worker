"""Independent label audit and historical comparison of plain NLI framing."""
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
LABELS={0:"S",1:"N",2:"C"}
SAMPLE_SHA="33719dab7922855345fa90526441c1828358ce692f1d3fcd1e1a54d02857a1a2"
ARMS=("original","guarded")


def score(rows, gold):
    predicted={r["case"]:r["raw"] if r["raw"]!="X" else None for r in rows}
    pairs=Counter((gold[k],v) for k,v in predicted.items())
    correct={k for k in gold if predicted.get(k)==gold[k]}
    metrics={f:sum(r[f] for r in rows) for f in
             ("prompt_tokens","output_tokens","total_tokens","latency_ms")}
    metrics.update(calls=len(rows),correct=len(correct),unresolved=sum(v is None for v in predicted.values()),
                   contradiction_recall_count=pairs["C","C"],false_nonneutral=pairs["N","S"]+pairs["N","C"],
                   conflicts=0,predictions=predicted)
    return metrics,correct,{label:{p or "X":n for (g,p),n in pairs.items() if g==label} for label in LABELS.values()}


def audit(data,sample,old):
    assert len(data)<=1024*1024 and sha256(sample).hexdigest()==SAMPLE_SHA
    gold={f"snli-{r['row']}":LABELS[r["label"]] for r in json.loads(sample)}
    assert Counter(gold.values())=={"S":10,"N":10,"C":10}
    header,*rows,final=[json.loads(line) for line in data.splitlines()]
    assert header["protocol"]=="snli-framing-v1" and header["sample_sha"]==SAMPLE_SHA
    assert final["kind"]=="summary"
    expected=[(k,arm) for i,k in enumerate(gold) for arm in ARMS[i%2:]+ARMS[:i%2]]
    assert [(r["case"],r["arm"]) for r in rows]==expected
    for r in rows:
        assert (r["kind"],r["status"],r["model"],r["finish"],r["error"])==("attempt",200,"phi4-mini-q4","stop",None)
        assert r["prompt_tokens"]==r["preflight_tokens"] and r["prompt_tokens"]+r["output_tokens"]==r["total_tokens"]
        assert r["raw"] in ("S","C","N","X")
    out={}
    correct={}
    for arm in ARMS:
        metrics,correct[arm],confusion=score([r for r in rows if r["arm"]==arm],gold)
        assert metrics==final["result"][arm]
        out[arm]=dict(metrics,confusion=confusion)
    a,b=(correct[x] for x in ARMS)
    out["matched"]=dict(cases=len(gold),original_correct=len(a),guarded_correct=len(b),
                        both_correct=len(a&b),original_only=len(a-b),guarded_only=len(b-a))
    assert out["matched"]==final["result"]["matched"]
    historical=json.loads(old)["result"]
    all_preds={"engineering":historical["original"]["predictions"],
               "insufficiency_first":historical["guarded"]["predictions"],
               "plain_full":out["original"]["predictions"],"plain_pair":out["guarded"]["predictions"]}
    assert all(set(p)==set(gold) for p in all_preds.values())
    out["historical_comparison"]={f"{a}:{b}":sum(all_preds[a][k]!=all_preds[b][k] for k in gold)
                                  for a in all_preds for b in all_preds if a<b}
    out["all_four_correct"]=sum(all(p[k]==g for p in all_preds.values()) for k,g in gold.items())
    return out


if __name__=="__main__":
    print(json.dumps(audit(sys.stdin.buffer.read(1024*1024+1),
                          (ROOT/"evidence-workspace/snli/sample.json").read_bytes(),
                          (ROOT/"runs/20261201-snli-transfer/summary.json").read_bytes()),
                     indent=2,sort_keys=True))
