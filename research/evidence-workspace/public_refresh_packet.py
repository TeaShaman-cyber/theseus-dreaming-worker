"""Research packet custody; source association is not semantic support."""
import hashlib
import re

import public_refresh_utility as utility

PROTOCOL="packet-v1"
OLD_SUFFIX=("Output the chosen action, a pipe separator, the substantive statement, then a pipe separator and PI. "
            "P and I denote the supplied sources.")
NEW_SUFFIX=("Output the chosen action, a pipe separator, then the substantive statement. "
            "Do not append source labels or a citation field. The system records the exact input packet separately.")


def messages(c):
    result=utility.payload(c,2)["messages"]
    text=result[0]["content"]
    if text.count(OLD_SUFFIX)!=1:
        raise ValueError("system prompt changed")
    result[0]["content"]=text.replace(OLD_SUFFIX,NEW_SUFFIX)
    return result


def binding(c):
    if c not in utility.roster():
        raise ValueError("frozen case required")
    result=[]
    for role,key in (("prior","prior"),("incoming","event")):
        record=c[key+"_record"]
        result.append(dict(role=role,id=c[key],
            **{k:v for k,v in record.items() if k!="text"}))
    return result


def project(c,text,finish,*,legacy=False):
    if finish!="stop" or not isinstance(text,str) or len(text)>2000:
        return None
    if legacy:
        pattern=r"(UPDATE|RETAIN|DEFER)[ \t]*\|([^|\r\n]+)\|([^|\r\n]+)"
    else:
        pattern=r"(UPDATE|RETAIN|DEFER) \| ([^|\r\n]+)"
    m=re.fullmatch(pattern,text.strip())
    if not m or not m[2].strip() or (legacy and not m[3].strip()):
        return None
    result=dict(action=m[1],claim=m[2].strip(),input_packet=binding(c),
                fixture_sha=utility.refresh.FIXTURE_SHA,support_status="UNASSESSED",
                raw_sha=hashlib.sha256(text.encode()).hexdigest())
    if legacy:
        result.update(original_marker=m[3].strip(),diagnostic_only=True)
    return result


def parse(c,text,finish):
    return project(c,text,finish)


def legacy_extract(c,text,finish):
    return project(c,text,finish,legacy=True)
