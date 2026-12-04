"""Research packet custody; source association is not semantic support."""
import hashlib
import re

import public_refresh_utility as utility

PROTOCOL="packet-v1"
FRESH_PROTOCOL="fresh-packet-v1"
FULL_PROTOCOL="fresh-packet-complete-v1"
OLD_SUFFIX=("Output the chosen action, a pipe separator, the substantive statement, then a pipe separator and PI. "
            "P and I denote the supplied sources.")
NEW_SUFFIX=("Output the chosen action, a pipe separator, then the substantive statement. "
            "Do not append source labels or a citation field. The system records the exact input packet separately.")


def messages(c,*,protocol=PROTOCOL):
    result=utility.payload(c,2)["messages"]
    text=result[0]["content"]
    if text.count(OLD_SUFFIX)!=1:
        raise ValueError("system prompt changed")
    result[0]["content"]=text.replace(OLD_SUFFIX,NEW_SUFFIX)
    if protocol==FULL_PROTOCOL:
        before="Write one or two short sentences, at most 50 words, stating the actual result and relevant uncertainty."
        if result[0]["content"].count(before)!=1:
            raise ValueError("compression instruction changed")
        result[0]["content"]=result[0]["content"].replace(before,"State the actual result and relevant uncertainty.")
    return result


def cohort(protocol):
    if protocol in (None,PROTOCOL):
        return utility.roster(),utility.refresh.FIXTURE_SHA
    if protocol in (FRESH_PROTOCOL,FULL_PROTOCOL):
        import fresh_public_refresh as fresh
        return fresh.residual(),fresh.FIXTURE_SHA
    raise ValueError("proposal protocol")


def binding(c,*,protocol=PROTOCOL):
    if c not in cohort(protocol)[0]:
        raise ValueError("frozen case required")
    result=[]
    for role,key in (("prior","prior"),("incoming","event")):
        record=c[key+"_record"]
        result.append(dict(role=role,id=c[key],
            **{k:v for k,v in record.items() if k!="text"}))
    return result


def project(c,text,finish,*,legacy=False,protocol=PROTOCOL):
    if finish!="stop" or not isinstance(text,str) or len(text)>2000:
        return None
    if legacy:
        pattern=r"(UPDATE|RETAIN|DEFER)[ \t]*\|([^|\r\n]+)\|([^|\r\n]+)"
    else:
        pattern=r"(UPDATE|RETAIN|DEFER) \| ([^|\r\n]+)"
    m=re.fullmatch(pattern,text.strip())
    if not m or not m[2].strip() or (legacy and not m[3].strip()):
        return None
    result=dict(action=m[1],claim=m[2].strip(),input_packet=binding(c,protocol=protocol),
                fixture_sha=cohort(protocol)[1],support_status="UNASSESSED",
                raw_sha=hashlib.sha256(text.encode()).hexdigest())
    if legacy:
        result.update(original_marker=m[3].strip(),diagnostic_only=True)
    return result


def parse(c,text,finish,*,protocol=PROTOCOL):
    return project(c,text,finish,protocol=protocol)


def legacy_extract(c,text,finish):
    return project(c,text,finish,legacy=True)
