"""Recompute paired outcomes and exact terminology preservation independently."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
RUNS=HERE.parent
KEYS=[f"{t}/{g}/ru" for t in ("time","all","threshold","actor","condition","revision") for g in ("S","C","N")]


def load(path):
    return json.loads(path.read_bytes())


def rows(name):
    h,*rs,end=[json.loads(line) for line in (HERE/name).read_bytes().splitlines()]
    assert h["source_sha"]=="421e33df9287acec86a74e80c31da154ace45163"
    assert h["translation_sha"]=="3bd6a167341e9efbcddc612d746ed36af6c23494464eec8affe95b8908bdab43"
    assert [r["case"] for r in rs]==KEYS and end["kind"]=="summary"
    return rs,end["result"]


def top(p):
    winners=[k for k in p if p[k]==max(p.values())]
    return winners[0] if len(winners)==1 else None


def paired(gold,before,after):
    a={k for k in gold if before[k]==gold[k]}
    b={k for k in gold if after[k]==gold[k]}
    return dict(prior_correct=len(a),translated_correct=len(b),both_correct=len(a&b),
                improved=len(b-a),regressed=len(a-b),neither=len(set(gold)-(a|b)))


def historical(name,field):
    p=load(RUNS/name/"audit.json")
    return p["predictions"] if field=="encoder" else {k:v["joint_policy"] for k,v in p["cases"].items()}


def model_comparison():
    gold={k:k.split("/")[1] for k in KEYS}
    enc,es=rows("encoder-receipt.jsonl")
    ep={r["case"]:top(dict(zip(("C","S","N"),r["logits"]))) for r in enc}
    counts=Counter((gold[k],ep[k]) for k in gold)
    assert es["all"]["raw"]["correct"]==sum(counts[g,g] for g in ("S","C","N"))
    assert es["all"]["raw"]["contradiction_recall_count"]==counts["C","C"]
    assert es["all"]["raw"]["false_nonneutral"]==counts["N","S"]+counts["N","C"]
    hs,hsum=rows("hindsight-receipt.jsonl")
    hp={}
    levels={}
    for r in hs:
        x=r["response"]["answers"]
        relation=top(x["relation"]["probabilities"])
        level=top(x["sufficient"]["probabilities"])
        hp[r["case"]]=relation if level=="2" and relation in ("S","C") else "DEFER"
        levels[r["case"]]=level
    pg={k:"DEFER" if g=="N" else g for k,g in gold.items()}
    assert hsum["correct_decisive"]==sum(hp[k]==g and g!="DEFER" for k,g in pg.items())
    assert hsum["neutral_deferred"]==sum(hp[k]==g=="DEFER" for k,g in pg.items())
    assert hsum["false_decisive"]==sum(hp[k] in ("S","C") and hp[k]!=g for k,g in pg.items())
    out={}
    for name,pred,labels,previous in (("encoder",ep,gold,historical("20261201-bilingual-nli","encoder")),
                                      ("hindsight",hp,pg,historical("20261201-hindsight-sufficiency","hs"))):
        out[name]={"translated":pred,"matched":{}}
        for lang in ("ru","en"):
            before={k:previous[k.rsplit("/",1)[0]+"/"+lang] for k in KEYS}
            out[name]["matched"][lang]=paired(labels,before,pred)
    return out


def dictionary():
    spec=load(HERE/"dictionary-input.json")
    receipt=load(HERE/"dictionary.json")
    assert receipt["input_sha"]==hashlib.sha256((HERE/"dictionary-input.json").read_bytes()).hexdigest()
    assert len(receipt["response"])==len(receipt["request"])==12
    assert [r["Text"] for r in receipt["request"][:6]]==spec["sentences"]
    result={}
    for arm,offset in (("plain",0),("marked",6)):
        hits=[]
        for i,sentence in enumerate(spec["sentences"]):
            term=next(t for k,t in spec["terms"].items() if k in sentence)
            translations=receipt["response"][i+offset]["translations"]
            assert len(translations)==1 and translations[0]["to"]=="en"
            text=translations[0]["text"]
            hits.append(bool(re.search(r"(?<![\w-])"+re.escape(term)+r"(?![\w-])",text)))
        result[arm]=dict(exact=sum(hits),cases=len(hits),matches=hits)
    return result


if __name__=="__main__":
    print(json.dumps(dict(models=model_comparison(),dictionary=dictionary()),indent=2,sort_keys=True))
