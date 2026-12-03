"""Research-only exact predicates over manually bound closed intervals (#184)."""
from collections import Counter
from decimal import Decimal
from fractions import Fraction
import hashlib
import itertools
import json
import operator
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[2]
ARCHIVE=ROOT/"research/runs/20261203-quantitative-premises"
FIXTURE_SHA="c5be2f2b73377b3625d4460f241ef1d00361233b33d21f44071c7976345c4791"
SCOPE=("subject","revision","metric","measurement")
SCALES={"s":Fraction(1000),"ms":Fraction(1),"us":Fraction(1,1000)}
OPS={"<":operator.lt,"<=":operator.le,">":operator.gt,">=":operator.ge,
     "==":operator.eq,"!=":operator.ne}
DECIMAL=re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?")
CLAIM_FIELDS=set(SCOPE)|{"unit","op","threshold","window"}
ROW_FIELDS=set(SCOPE)|{"id","kind","role","observed_at","unit","lower","upper"}


def quantity(value,unit):
    if (type(value) is not str or len(value)>32 or not DECIMAL.fullmatch(value)
            or type(unit) is not str or unit not in SCALES):
        raise ValueError("invalid exact quantity")
    return Fraction(value)*SCALES[unit]


def predicate(lo,hi,op,threshold):
    if (any(type(x) is not Fraction for x in (lo,hi,threshold))
            or lo>hi or type(op) is not str or op not in OPS):
        raise ValueError("invalid closed interval or predicate")
    if op in ("==","!="):
        equal="T" if lo==hi==threshold else "F" if not lo<=threshold<=hi else "U"
        return {"T":"F","F":"T","U":"U"}[equal] if op=="!=" else equal
    lower,upper=OPS[op](lo,threshold),OPS[op](hi,threshold)
    if lower==upper:
        return "T" if lower else "F"
    return "U"


def identifier(x):
    return type(x) is str and 0<len(x)<=128 and bool(x.strip())


def tick(x):
    return type(x) is int and -(2**63)<=x<2**63


def validate_claim(claim):
    if (type(claim) is not dict or set(claim)!=CLAIM_FIELDS
            or not all(identifier(claim[k]) for k in SCOPE)
            or type(claim["op"]) is not str or claim["op"] not in OPS):
        raise ValueError("invalid claim")
    w=claim["window"]
    if type(w) is not list or len(w)!=2 or not all(map(tick,w)) or w[0]>w[1]:
        raise ValueError("invalid time window")
    return quantity(claim["threshold"],claim["unit"])


def exclusion(row,claim):
    if any(k not in row for k in SCOPE):
        return "missing-scope"
    if not all(identifier(row[k]) for k in SCOPE):
        raise ValueError("invalid evidence scope")
    if any(row[k]!=claim[k] for k in SCOPE):
        return "scope-mismatch"
    if row.get("kind")!="receipt" or row.get("role")!="independent":
        return "source-kind"
    if "observed_at" not in row:
        return "missing-time"
    observed=row["observed_at"]
    if not tick(observed):
        raise ValueError("invalid observation time")
    if not claim["window"][0]<=observed<=claim["window"][1]:
        return "outside-window"
    return None


def interval(row):
    if not {"lower","upper","unit"}<=set(row):
        raise ValueError("missing interval")
    lo,hi=(quantity(row[k],row["unit"]) for k in ("lower","upper"))
    if lo>hi:
        raise ValueError("reversed interval")
    return lo,hi


def outcome(intervals,coverage,op,threshold):
    if coverage!="COMPLETE":
        return None,"unassessed"
    if not intervals:
        return "U","no-eligible"
    if max(lo for lo,_ in intervals)>min(hi for _,hi in intervals):
        return "U","conflict"
    states={predicate(lo,hi,op,threshold) for lo,hi in intervals}
    if states in ({"T"},{"F"}):
        return next(iter(states)),"unanimous"
    return "U","mixed"


def evaluate(case):
    if type(case) is not dict or not {"claim","rows","coverage"}<=set(case):
        raise ValueError("invalid case")
    claim,rows,coverage=(case[k] for k in ("claim","rows","coverage"))
    threshold=validate_claim(claim)
    if coverage not in ("COMPLETE","PARTIAL","STALE") or type(rows) is not list or len(rows)>64:
        raise ValueError("invalid coverage or evidence bound")
    eligible={}
    excluded={}
    for row in rows:
        if (type(row) is not dict or not set(row)<=ROW_FIELDS or not identifier(row.get("id"))
                or row["id"] in eligible or row["id"] in excluded):
            raise ValueError("invalid or duplicate evidence identity")
        reason=exclusion(row,claim)
        if reason is None:
            eligible[row["id"]]=interval(row)
        else:
            excluded[row["id"]]=reason
    state,reason=outcome(list(eligible.values()),coverage,claim["op"],threshold)
    return dict(state=state,reason=reason,eligible=sorted(eligible),excluded=dict(sorted(excluded.items())))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frozen_fixture():
    path=ARCHIVE/"fixture.json"
    if sha(path)!=FIXTURE_SHA:
        raise ValueError("fixture identity")
    f=json.loads(path.read_bytes())
    # Paths are fixed by the exact fixture digest, never accepted from a caller.
    for name,digest in f["source_pins"].items():
        if sha(ROOT/name)!=digest:
            raise ValueError("source identity")
    return f


def historic(f,results):
    a=json.loads((ROOT/"research/runs/20261202-tdecision/audit.json").read_bytes())
    b=json.loads((ROOT/"research/runs/20261203-tdecision-packets/audit.json").read_bytes())
    out=[]
    for h in f["historical"]:
        actual=(a["cases"][h["arm"]][h["case"]] if h["phase"]=="A"
                else b["result"]["per_case"][h["case"]]["fresh"])
        if actual!=h["actual"]:
            raise ValueError("historical observation identity")
        out.append(dict(h,typed_state=results[h["bound_case"]]["state"]))
    return out


def grid_report(grid):
    counts=Counter()
    units=0
    scales={"s":Decimal("0.001"),"ms":Decimal(1),"us":Decimal(1000)}
    values=range(grid["minimum"],grid["maximum"]+1)
    for lo,hi in itertools.combinations_with_replacement(values,2):
        for t,op in itertools.product(values,grid["operators"]):
            answer=predicate(Fraction(lo),Fraction(hi),op,Fraction(t))
            counts[answer]+=1
            for unit in grid["units"]:
                a,b,c=(quantity(format(Decimal(x)*scales[unit],"f"),unit) for x in (lo,hi,t))
                if predicate(a,b,op,c)!=answer:
                    raise ValueError("unit invariance")
                units+=1
    return dict(predicates=sum(counts.values()),states=dict(counts),unit_checks=units)


def naive_report(cases,results):
    counts={k:Counter() for k in ("lower","upper","midpoint")}
    for case in cases:
        r=results[case["id"]]
        if len(r["eligible"])!=1 or r["reason"] not in ("mixed","unanimous"):
            continue
        row=next(row for row in case["rows"] if row["id"]==r["eligible"][0])
        lo,hi=interval(row)
        claim=case["claim"]
        threshold=quantity(claim["threshold"],claim["unit"])
        for name,value in (("lower",lo),("upper",hi),("midpoint",(lo+hi)/2)):
            answer="T" if OPS[claim["op"]](value,threshold) else "F"
            counts[name]["observed"]+=1
            counts[name]["correct" if answer==r["state"] else
                         "false_decisive" if r["state"]=="U" else "wrong_polarity"]+=1
    return {k:dict(v) for k,v in counts.items()}


def report():
    f=frozen_fixture()
    results={c["id"]:evaluate(c) for c in f["cases"]}
    if any(results[c["id"]]!=c["expected"] for c in f["cases"]):
        raise ValueError("fixture verdict mismatch")
    invalid=[]
    for c in f["invalid"]:
        try:
            evaluate(c)
        except ValueError:
            invalid.append(c["id"])
        else:
            raise ValueError("invalid case admitted")
    return dict(protocol=f["protocol"],fixture_sha=FIXTURE_SHA,source_pins=f["source_pins"],
                model_calls=0,cases=results,invalid_rejected=invalid,
                states=dict(Counter(r["state"] or "UNASSESSED" for r in results.values())),
                grid=grid_report(f["grid"]),naive=naive_report(f["cases"],results),
                historical=historic(f,results))


if __name__=="__main__":
    if len(sys.argv)!=1:
        raise SystemExit("offline replay takes no arguments")
    print(json.dumps(report(),sort_keys=True,indent=2))
