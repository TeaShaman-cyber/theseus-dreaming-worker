"""Offline composition of already observed matched decisions, never acceptance."""
from collections import Counter
import json
from pathlib import Path
import sys

import azure_translation as az
import bilingual_nli as bi
import clef_sufficiency as cf
import hindsight_sufficiency as hs
import nli_encoder as enc
import translated_local as tl
import xnli_transfer as xn
from pilot import strict_load

RUNS=Path(__file__).resolve().parents[1]/"runs"
PINS={
    "bilingual-nli":"4d060bab743d78cbf8ec04cac30bbade5428fafb53cbfa673d03d60d097d983e",
    "hindsight-sufficiency":"ee57a36ea64a8320fa1c94a20b07d3108415abcd8ef8d696e9cf8e8b7b84281f",
    "azure-translation":"59d05631d1effb9783fac9ff8fe41ff013cf85ebbb994e2a0a912c03ba7e4114",
    "translated-local":"86c49945b13129de76f4faa19ab19d933ecd8743cbda7abc6f99a787f844cbcd",
    "xnli-transfer":"3fcb5031c2d2e272797d20237e5e697f5dc62f09b66d76fb030ed6adea0d262e",
}
ARMS=("ru","azure","en")
DECISIVE=("S","C")
POLICIES=("encoder","judge","sufficiency","agreement")


def decisions(encoder,judge,level):
    if (encoder not in (*DECISIVE,"N",None) or judge not in (*DECISIVE,"N",None)
        or (level is not None and (type(level) is not int or level not in (0,1,2)))):
        raise ValueError("invalid judgment")
    e=encoder if encoder in DECISIVE else "DEFER"
    j=hs.policy(judge,level)
    return dict(encoder=e,judge=j,sufficiency=e if level==2 else "DEFER",
                agreement=e if e==j else "DEFER")


def score(rows,outputs):
    n=Counter()
    for r,o in zip(rows,outputs,strict=True):
        g=r["gold"]
        n["correct_decisive"]+=o==g and g in DECISIVE
        n["false_decisive"]+=o in DECISIVE and o!=g
        n["neutral_deferred"]+=o=="DEFER" and g=="N"
        n["decisive_deferred"]+=o=="DEFER" and g in DECISIVE
    return dict(**{k:n[k] for k in ("correct_decisive","false_decisive","neutral_deferred","decisive_deferred")},
                correct=n["correct_decisive"]+n["neutral_deferred"],observed=len(rows))


def changes(rows,before,after):
    a={r["id"] for r,o in zip(rows,before,strict=True) if o==("DEFER" if r["gold"]=="N" else r["gold"])}
    b={r["id"] for r,o in zip(rows,after,strict=True) if o==("DEFER" if r["gold"]=="N" else r["gold"])}
    return dict(improved=len(b-a),regressed=len(a-b),unchanged_correct=len(a&b),unchanged_wrong=len(rows)-len(a|b))


def analyze(rows):
    if (not rows or len({r["id"] for r in rows})!=len(rows)
        or any(r["gold"] not in ("S","C","N") or type(r["tokens"]) is not int or r["tokens"]<=0 for r in rows)):
        raise ValueError("invalid case roster")
    out=[decisions(r["encoder"],r["judge"],r["level"]) for r in rows]
    outcomes={p:[o[p] for o in out] for p in POLICIES}
    active=[r for r in rows if r["encoder"] in DECISIVE]
    active_tokens=sum(r["tokens"] for r in active)
    result=dict(policies={p:score(rows,outputs) for p,outputs in outcomes.items()},
        cascade=dict(judge_calls=len(active),skipped_calls=len(rows)-len(active),judge_tokens=active_tokens,
                     skipped_tokens=sum(r["tokens"] for r in rows)-active_tokens),
        shared_wrong_decisive=sum(o in DECISIVE and o!=r["gold"] for r,o in zip(rows,outcomes["agreement"],strict=True)),
        agreement_vs_judge=changes(rows,outcomes["judge"],outcomes["agreement"]),
        agreement_vs_encoder=changes(rows,outcomes["encoder"],outcomes["agreement"]),
        sufficiency_vs_encoder=changes(rows,outcomes["encoder"],outcomes["sufficiency"]),
        cases=[dict(r,outcomes=o) for r,o in zip(rows,out,strict=True)])
    return result


def checked_archive(name):
    p=RUNS/("20261201-"+name)
    manifest=(p/"SHA256SUMS").read_bytes()
    if enc.digest(manifest)!=PINS[name]:raise ValueError("archive manifest identity")
    for line in manifest.decode().splitlines():
        expected,f=line.split("  ",1)
        if Path(f).name!=f or enc.digest((p/f).read_bytes())!=expected:raise ValueError("archive member identity")
    return p


def verified_rows(path,verify,expected):
    data=path.read_bytes()
    actual=verify(data)
    if actual["status"]!="COMPLETE" or actual!=strict_load(expected.read_bytes()):
        raise ValueError("incomplete or changed archive")
    return [strict_load(l) for l in data.splitlines()][1:-1]


def matched_encoder(record,c):
    prediction,pair_sha=record
    if enc.pair_digest(c)!=pair_sha:
        raise ValueError("matched input mismatch")
    return prediction


def engineering():
    b=checked_archive("bilingual-nli")
    h=checked_archive("hindsight-sufficiency")
    t=checked_archive("translated-local")
    a=checked_archive("azure-translation")
    original=verified_rows(b/"receipt.jsonl",bi.verify,b/"summary.json")
    translated=verified_rows(t/"encoder-receipt.jsonl",tl.encoder_verify,t/"encoder-summary.json")
    e={}
    for c,r in zip(bi.CASES,original,strict=True):
        e[c["id"].rsplit("/",1)[0],c["suite"]]=(enc.classify(r["logits"]),r["pair_sha"])
    for c,r in zip(tl.CASES,translated,strict=True):
        e[c["id"].rsplit("/",1)[0],"azure"]=(enc.classify(r["logits"]),r["pair_sha"])
    gold={c["id"].rsplit("/",1)[0]:c["gold"] for c in bi.CASES}
    judges={m:{a:[] for a in ARMS} for m in (*cf.MODELS,"hindsight")}
    def append(m,arm,c,relation,level,tokens):
        k=c["id"].rsplit("/",1)[0]
        if c["gold"]!=gold[k]:raise ValueError("gold mismatch")
        judges[m][arm].append(dict(id=k,gold=gold[k],encoder=matched_encoder(e[k,arm],c),judge=relation,level=level,tokens=tokens))
    hs_rows=verified_rows(h/"receipt.jsonl",hs.verify,h/"summary.json")
    for (c,arm),r in zip(hs.roster(),hs_rows,strict=True):
        if arm=="joint":
            append("hindsight",c["suite"],c,*hs.answers(c,arm,r),r["response"]["usage"]["input_tokens"])
    for c,r in zip(tl.CASES,verified_rows(t/"hindsight-receipt.jsonl",tl.hs_verify,t/"hindsight-summary.json"),strict=True):
        append("hindsight","azure",c,*hs.answers(c,"joint",r),r["response"]["usage"]["input_tokens"])
    tr=strict_load((a/"translation.json").read_bytes())
    raw=(a/"receipt.jsonl").read_bytes()
    verified=az.verify(raw,tr)
    if verified["status"]!="COMPLETE" or verified!=strict_load((a/"summary.json").read_bytes()):
        raise ValueError("azure receipt")
    rows=[strict_load(l) for l in raw.splitlines()][1:]
    for (c,m,arm),r in zip(az.roster(tr),rows,strict=True):
        append(m,arm,c,*cf.evaluate(c,m,{k:v for k,v in r.items() if k!="arm"}),
               r["response"]["result"]["usage"]["input_tokens"])
    return finish(judges,gold)


def finish(judges,gold):
    result={}
    for m,arms in judges.items():
        result[m]={}
        for a,rows in arms.items():
            if len(rows)!=len(gold) or {r["id"]:r["gold"] for r in rows}!=gold:
                raise ValueError("incomplete matched observations")
            result[m][a]=analyze(sorted(rows,key=lambda r:r["id"]))
    return result


def external():
    a=checked_archive("xnli-transfer")
    sel=strict_load((a/"selection.json").read_bytes())
    manifest=strict_load((a/"translation.json").read_bytes())
    clef=xn.read_rows(a/"clef.jsonl")
    encoder=xn.read_rows(a/"encoder.jsonl")
    verified=xn.summary(sel,manifest,clef,encoder)
    if verified["status"]!="COMPLETE" or verified!=strict_load((a/"summary.json").read_bytes()):
        raise ValueError("external archive")
    gold={c["id"]:c["gold"] for c in sel["cases"]}
    preds={r["case"]:enc.classify(r["logits"]) for r in encoder}
    judges={m:{a:[] for a in ARMS} for m in cf.MODELS}
    for r in clef:
        k,arm=r["case"].rsplit("/",1)
        result=r["response"]["result"]
        answers=result["answers"]
        relation=cf.top(answers["relation"]["probabilities"],("S","C","N"))
        level=cf.top(answers["sufficient"]["probabilities"],("0","1","2"))
        judges[r["model"]][arm].append(dict(id=k,gold=gold[k],encoder=preds[r["case"]],judge=relation,
            level=int(level) if level is not None else None,tokens=result["usage"]["input_tokens"]))
    return finish(judges,gold)


def run():
    return dict(protocol="decision-composition-v1",model_calls=0,source_manifests=PINS,
                datasets=dict(engineering=engineering(),xnli=external()))


if __name__=="__main__":
    if len(sys.argv)!=1:raise SystemExit("offline replay takes no arguments")
    print(json.dumps(run(),sort_keys=True,indent=2))
