"""Independent score and resource audit, without importing encoder code."""
from collections import Counter
import json
from pathlib import Path
import statistics
import sys

ROOT=Path(__file__).resolve().parents[2]
LABELS=("C","S","N")
EXPECTED={
    "relation":{"replay-match":"S","replay-mismatch":"C","replay-reported":"N",
        "digest-match":"S","digest-mismatch":"C","digest-unchecked":"N",
        "order-required":"S","order-optional":"C","order-other":"N",
        "coverage-complete":"S","coverage-missing":"C","coverage-hypothetical":"N"},
    "insufficient":{"backup-restored":"S","backup-corrupt":"C","backup-listed":"N",
        "test-complete":"S","test-failed":"C","test-started":"N",
        "approval-granted":"S","approval-refused":"C","approval-conditional":"N",
        "measurement-ambiguous":"N","scope-other":"N","reported-claim":"N"},
}
EXCLUDED={"relation/replay-reported","relation/order-other",
          "insufficient/scope-other","insufficient/reported-claim"}


def audit(data,sample):
    gold={"snli/snli-"+str(r["row"]):{0:"S",1:"N",2:"C"}[r["label"]]
          for r in json.loads(sample)}
    for suite,labels in EXPECTED.items():
        gold.update({suite+"/"+k:v for k,v in labels.items()})
    head,*rows,final=[json.loads(line) for line in data.splitlines()]
    assert head["protocol"]=="nli-encoder-v1" and head["labels"]==list(LABELS)
    assert final["kind"]=="summary"
    assert len(rows)==len(gold)==54 and {r["case"] for r in rows}==set(gold)
    predictions={}
    for r in rows:
        scores=r["logits"]
        assert len(scores)==3
        best=max(scores)
        predictions[r["case"]]=LABELS[scores.index(best)] if scores.count(best)==1 else "X"
    result={}
    for suite in ("all","snli","relation","insufficient"):
        selected=[r for r in rows if suite=="all" or r["case"].startswith(suite+"/")]
        metrics={}
        for arm in ("raw","eligible"):
            counts=Counter((gold[r["case"]],"N" if arm=="eligible" and r["case"] in EXCLUDED
                            else predictions[r["case"]]) for r in selected)
            metrics[arm]=dict(cases=len(selected),correct=sum(counts[g,g] for g in LABELS),
                contradiction_recall_count=counts["C","C"],false_nonneutral=counts["N","S"]+counts["N","C"],
                unresolved=sum(counts[g,"X"] for g in LABELS),
                confusion={g:{p:counts[g,p] for p in (*LABELS,"X")} for g in LABELS})
        metrics.update(observed=len(selected),tokens=sum(len(r["ids"]) for r in selected),
                       latency_ns=sum(r["latency_ns"] for r in selected))
        assert metrics==final["result"][suite]
        result[suite]=metrics
    times=[r["latency_ns"] for r in rows]
    return dict(result=result,predictions=predictions,
                resources=dict(median_ns=statistics.median(times),max_ns=max(times),
                               min_ns=min(times),peak_rss_kib=head["peak_rss_kib"],
                               init_ns=head["init_ns"]))


if __name__=="__main__":
    print(json.dumps(audit(sys.stdin.buffer.read(1024*1024+1),
                          (ROOT/"evidence-workspace/snli/sample.json").read_bytes()),
                     indent=2,sort_keys=True))
