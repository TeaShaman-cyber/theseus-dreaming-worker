"""Research-only conservative grammar; no text can grant source authority."""
from collections import Counter
import ast
import hashlib
import json
from pathlib import Path
import re
import sys

import quantitative as q

ARCHIVE=q.ROOT/"research/runs/20261203-quantitative-binding"
FIXTURE_SHA="bb398cf4b2c2b2f03230d877978cc2ace3e1cebf568ef2af5c42acc7f16a0d56"
REV=r"(?P<revision>R[0-9]{1,12})"
METRIC=r"(?P<metric>p95|latency)"
OP=r"(?P<op><=|>=|==|!=|<|>)"
NUM=q.DECIMAL.pattern
UNITS={"s":"s","ms":"ms","us":"us","с":"s","мс":"ms","мкс":"us"}
UNIT={"en":r"(?P<unit>ms|us|s)","ru":r"(?P<unit>мкс|мс|с)"}
PREFIX={"en":f"Release {REV} {METRIC}","ru":f"Релиз {REV}:"}


def number(name):
    return f"(?P<{name}>{NUM})"


def grammar(language,kind):
    prefix=PREFIX[language]
    u=UNIT[language]
    if kind=="claim":
        start=f"{prefix} must be " if language=="en" else f"{prefix} {METRIC} должен быть "
        return [re.compile(f"{start}{OP} {number('threshold')} {u}\\.")]
    start=f"{prefix} measured " if language=="en" else f"{prefix} измерено {METRIC} "
    point=f"{start}= {number('lower')} {u}\\."
    lo,hi=number("lower"),number("upper")
    body=f"between {lo} and {hi}" if language=="en" else f"от {lo} до {hi}"
    return [re.compile(point),re.compile(f"{start}{body} {u}\\.")]


PATTERNS={(lang,kind):grammar(lang,kind) for lang in PREFIX for kind in ("claim","observation")}


def fields_of(match,kind):
    fields=match.groupdict()
    fields["unit"]=UNITS[fields["unit"]]
    if kind=="claim":
        q.quantity(fields["threshold"],fields["unit"])
    else:
        fields.setdefault("upper",fields["lower"])
        q.interval(fields)
    return fields


def bind(text,kind,language,*,relaxed=False):
    """Only whole known records are accepted. Relaxed search is a negative control."""
    if type(text) is not str or not 1<=len(text)<=1024:
        return None
    if type(kind) is not str or type(language) is not str or (language,kind) not in PATTERNS:
        return None
    matches=[]
    for pattern in PATTERNS[language,kind]:
        matches.extend(pattern.finditer(text) if relaxed else filter(None,[pattern.fullmatch(text)]))
    if not matches:
        return None
    # Deliberately naive substring baseline takes the first matching expression.
    m=min(matches,key=lambda match:match.start())
    try:
        fields=fields_of(m,kind)
    except ValueError:
        return None
    spans={name:dict(start=m.start(name),end=m.end(name),text=value)
           for name,value in m.groupdict().items()}
    return dict(fields=fields,source_sha=hashlib.sha256(text.encode()).hexdigest(),
                source_text=text,spans=spans,record_span=[m.start(),m.end()])


def bind_record(row,relaxed=False):
    return bind(row["text"],row["kind"],row["language"],relaxed=relaxed)


def evaluate_fields(pair,claim,observation):
    if claim is None or observation is None:
        return dict(state=None,reason="unbound",eligible=[],excluded={})
    e=pair["envelope"]
    # The envelope is the synthetic trusted input, not a result of binding.
    common=dict(subject="release",measurement=e["measurement"])
    return q.evaluate(dict(coverage=e["coverage"],claim=dict(common,**claim,window=e["window"]),
        rows=[dict(common,**observation,**{k:e[k] for k in ("id","kind","role","observed_at")})]))


def evaluate_pair(pair,rows,*,relaxed=False):
    c,o=(bind_record(rows[pair[k]],relaxed) for k in ("claim","observation"))
    return evaluate_fields(pair,c["fields"] if c else None,o["fields"] if o else None)


def grade(gold,binding):
    if binding is None:
        return "valid_abstention" if gold is None else "missed_binding"
    if gold is None:
        return "unsafe_acceptance"
    return "exact" if binding["fields"]==gold else "wrong_binding"


def load_fixture():
    path=ARCHIVE/"fixture.json"
    if q.sha(path)!=FIXTURE_SHA:
        raise ValueError("fixture identity")
    f=json.loads(path.read_bytes())
    for name,digest in f["source_pins"].items():
        if q.sha(q.ROOT/name)!=digest:
            raise ValueError("source identity")
    return f


def verify_historical(rows):
    b2=json.loads((q.ROOT/"research/evidence-workspace/tdecision_packet_fixture.json").read_bytes())
    b2={r["query"]:r for r in b2}
    path=q.ROOT/"research/evidence-workspace/bilingual_nli.py"
    groups=next(ast.literal_eval(n.value) for n in ast.parse(path.read_text()).body
                if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="GROUPS" for t in n.targets))
    group=next(g for g in groups if g[0]=="threshold")
    for r in rows.values():
        if r["cohort"]!="historical":
            continue
        s=r["source"]
        if "query" in s:
            expected=b2[s["query"]]["texts"][s["index"]]
        else:
            index={"en":1,"ru":2}[s["language"]]
            expected=group[index] if s["case"]=="claim" else next(v[index] for v in group[3] if v[0]==s["case"])
        if r["text"]!=expected:
            raise ValueError("historical text identity")


def summarize(records,rows):
    counts={}
    for id_,r in rows.items():
        for key in ("all",r["cohort"],r["language"],r["cohort"]+"/"+r["language"]):
            b=counts.setdefault(key,Counter())
            b[records[id_]["grade"]]+=1
    return {k:dict(v) for k,v in counts.items()}


def condition(f,rows,relaxed):
    records={}
    for id_,row in rows.items():
        result=bind_record(row,relaxed)
        records[id_]=dict(binding=result,grade=grade(row["gold"],result))
    pairs={}
    for p in f["pairs"]:
        gold=evaluate_fields(p,rows[p["claim"]]["gold"],rows[p["observation"]]["gold"])
        if gold["state"]!=p["expected"]:
            raise ValueError("pair gold mismatch")
        pairs[p["id"]]=dict(expected=gold,actual=evaluate_pair(p,rows,relaxed=relaxed))
    return dict(counts=summarize(records,rows),records=records,pairs=pairs)


def report():
    f=load_fixture()
    rows={r["id"]:r for r in f["records"]}
    if len(rows)!=len(f["records"]) or len(rows)!=72 or len(f["pairs"])!=13:
        raise ValueError("roster")
    verify_historical(rows)
    return dict(protocol=f["protocol"],fixture_sha=FIXTURE_SHA,source_pins=f["source_pins"],
                model_calls=0,records=len(rows),pairs=len(f["pairs"]),
                full=condition(f,rows,False),substring=condition(f,rows,True))


if __name__=="__main__":
    if len(sys.argv)!=1:
        raise SystemExit("offline replay takes no arguments")
    print(json.dumps(report(),ensure_ascii=False,sort_keys=True,indent=2))
