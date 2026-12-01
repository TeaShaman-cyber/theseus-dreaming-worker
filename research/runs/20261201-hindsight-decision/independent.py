"""Independent audit of Hindsight choice probabilities and prior encoder results."""
from collections import Counter
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
TOPICS=("time","all","threshold","actor","condition","revision")
LANGS=("en","ru")
LABELS=("S","C","N")
GOLD={f"{t}/{label}/{lang}":label for t in TOPICS for label in LABELS for lang in LANGS}


def audit(data, prior):
    header,*rows,final=[json.loads(line) for line in data.splitlines()]
    assert header["protocol"]=="hindsight-decision-v1"
    assert final["kind"]=="summary"
    expected=list(GOLD)
    for i in range(2,len(expected),4):
        expected[i:i+2]=expected[i:i+2][::-1]
    assert [r["case"] for r in rows]==expected
    predictions={}
    for r in rows:
        prob=r["response"]["answers"]["relation"]["probabilities"]
        assert set(prob)==set(LABELS) and abs(sum(prob.values())-1)<1e-6
        winners=[k for k in LABELS if prob[k]==max(prob.values())]
        predictions[r["case"]]=winners[0] if len(winners)==1 else "X"
        assert r["response"]["answers"]["relation"]["choice"] in winners
        assert r["response"]["usage"]["output_tokens"]==0
    before=json.loads(prior)["predictions"]
    assert set(before)==set(predictions)==set(GOLD)
    result={}
    comparison={}
    for lang in ("all",*LANGS):
        selected=[r for r in rows if lang=="all" or r["case"].endswith("/"+lang)]
        keys=[r["case"] for r in selected]
        counts=Counter((GOLD[k],predictions[k]) for k in keys)
        result[lang]=dict(cases=len(keys),observed=len(keys),
            correct=sum(counts[g,g] for g in LABELS),neutral_correct=counts["N","N"],
            contradiction_recall_count=counts["C","C"],false_nonneutral=counts["N","S"]+counts["N","C"],
            unresolved=sum(counts[g,"X"] for g in LABELS),
            confusion={g:{p:counts[g,p] for p in (*LABELS,"X")} for g in LABELS},
            input_tokens=sum(r["response"]["usage"]["input_tokens"] for r in selected),
            latency_ns=sum(r["latency_ns"] for r in selected))
        a={k for k in keys if before[k]==GOLD[k]}
        b={k for k in keys if predictions[k]==GOLD[k]}
        comparison[lang]=dict(deberta_correct=len(a),hindsight_correct=len(b),
            both_correct=len(a&b),deberta_only=len(a-b),hindsight_only=len(b-a),
            neither=len(set(keys)-(a|b)),agreement=sum(before[k]!="X" and before[k]==predictions[k] for k in keys))
    pairs=[(predictions[f"{t}/{g}/en"],predictions[f"{t}/{g}/ru"],g)
           for t in TOPICS for g in LABELS]
    result["paired"]=dict(observed=len(pairs),agree=sum(a!="X" and a==b for a,b,g in pairs),
                          both_correct=sum(a==b==g for a,b,g in pairs),
                          both_wrong_agree=sum(a!="X" and a==b!=g for a,b,g in pairs))
    assert result==final["result"]
    return dict(result=result,predictions=predictions,comparison=comparison)


if __name__=="__main__":
    print(json.dumps(audit(sys.stdin.buffer.read(1024*1024+1),
                          (ROOT/"runs/20261201-bilingual-nli/audit.json").read_bytes()),
                     sort_keys=True,indent=2))
