"""Research only: compare manually bound, report-level property observations."""
import hashlib


def label(value):
    return isinstance(value,str) and 0<len(value.strip())<=4096


def key(value):
    if type(value) is not list or len(value)!=3 or not all(label(x) for x in value):
        raise ValueError("property identity")
    return tuple(value)


def validate(sources,row):
    if set(row)!={"source","key","value","source_sha","span","quote"}:
        raise ValueError("observation shape")
    key(row["key"])
    if not label(row["value"]) or row["source"] not in sources:
        raise ValueError("source or value")
    record=sources[row["source"]]
    text=record["text"]
    if hashlib.sha256(text.encode()).hexdigest()!=record["text_sha256"] or row["source_sha"]!=record["text_sha256"]:
        raise ValueError("source hash")
    span=row["span"]
    if (type(span) is not list or len(span)!=2 or any(type(i) is not int for i in span)
            or not 0<=span[0]<span[1]<=len(text) or not label(row["quote"])
            or row["quote"]!=text[span[0]:span[1]]):
        raise ValueError("source span")


def relation(before,after,coverage):
    a={r["value"] for r in before}
    b={r["value"] for r in after}
    if coverage!="COMPLETE" or len(a)>1 or len(b)!=1:
        return "UNRESOLVED"
    if not a:
        return "NEW_OBSERVATION"
    return "SAME" if a==b else "DIFFERENT"


def compare(sources,prior,incoming,scope,rows,coverage):
    if prior not in sources or incoming not in sources or prior==incoming:
        raise ValueError("distinct known source pair required")
    if coverage not in ("COMPLETE","PARTIAL","STALE"):
        raise ValueError("coverage")
    keys=[key(x) for x in scope]
    if not keys or len(set(keys))!=len(keys):
        raise ValueError("scope roster")
    for row in rows:
        validate(sources,row)
    properties=[]
    for k in keys:
        a=[r for r in rows if r["source"]==prior and key(r["key"])==k]
        b=[r for r in rows if r["source"]==incoming and key(r["key"])==k]
        properties.append(dict(key=list(k),relation=relation(a,b,coverage),prior=a,incoming=b))
    relations={p["relation"] for p in properties}
    if relations & {"NEW_OBSERVATION","DIFFERENT"}:
        decision="REVIEW"
    elif relations=={"SAME"}:
        decision="SAME_REPORTED_PROPERTIES"
    else:
        decision="UNRESOLVED"
    return dict(decision=decision,properties=properties,coverage=coverage,
                binding_authority="AUTHOR_ANNOTATION",support_status="UNASSESSED")
