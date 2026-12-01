"""Independent audit of authored labels, recorded logits and language pairs."""
from collections import Counter
import json
import statistics
import sys

LABELS=("C","S","N")
TOPICS=("time","all","threshold","actor","condition","revision")
LANGS=("en","ru")
GOLD={f"{t}/{l}/{lang}":l for t in TOPICS for l in ("S","C","N") for lang in LANGS}


def audit(data):
    h,*rows,final=[json.loads(line) for line in data.splitlines()]
    assert h["protocol"]=="bilingual-nli-v1"
    assert h["labels"]==list(LABELS) and final["kind"]=="summary"
    expected=list(GOLD)
    for i in range(2,len(expected),4):
        expected[i:i+2]=expected[i:i+2][::-1]
    assert [r["case"] for r in rows]==expected
    predictions={}
    for r in rows:
        scores=r["logits"]
        best=max(scores)
        predictions[r["case"]]=LABELS[scores.index(best)] if scores.count(best)==1 else "X"
    result={}
    for suite in ("all",*LANGS):
        selected=[r for r in rows if suite=="all" or r["case"].endswith("/"+suite)]
        counts=Counter((GOLD[r["case"]],predictions[r["case"]]) for r in selected)
        metrics=dict(cases=len(selected),correct=sum(counts[g,g] for g in LABELS),
                     contradiction_recall_count=counts["C","C"],
                     false_nonneutral=counts["N","S"]+counts["N","C"],
                     unresolved=sum(counts[g,"X"] for g in LABELS),
                     confusion={g:{p:counts[g,p] for p in (*LABELS,"X")} for g in LABELS})
        result[suite]=dict(raw=metrics,eligible=metrics,observed=len(selected),
                           tokens=sum(len(r["ids"]) for r in selected),
                           latency_ns=sum(r["latency_ns"] for r in selected))
    pairs=[(predictions[f"{t}/{g}/en"],predictions[f"{t}/{g}/ru"],g)
           for t in TOPICS for g in ("S","C","N")]
    result["paired"]=dict(observed=len(pairs),agree=sum(a!="X" and a==b for a,b,g in pairs),
                          both_correct=sum(a==b==g for a,b,g in pairs),
                          both_wrong_agree=sum(a!="X" and a==b!=g for a,b,g in pairs))
    assert result==final["result"]
    return dict(result=result,predictions=predictions,
                resources=dict(median_ns=statistics.median(r["latency_ns"] for r in rows),
                               init_ns=h["init_ns"],peak_rss_kib=h["peak_rss_kib"]))


if __name__=="__main__":
    print(json.dumps(audit(sys.stdin.buffer.read(1024*1024+1)),indent=2,sort_keys=True))
