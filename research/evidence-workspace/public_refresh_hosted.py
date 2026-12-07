"""Public-only matched refresh; pinned no-tool transport, never production."""
from contextlib import ExitStack
import hashlib
import http.client
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

import public_refresh_utility as utility
import public_refresh_packet as packet
from refresh_hosted_transport.network_deadline import (
    DeadlineExpired, DeadlineReader, NetworkDeadlines, ResponseWindow,
)
from refresh_hosted_transport.response_journal import ResponseJournal, final_content
from refresh_hosted_transport.stream_evidence import StreamEvidence as DonorStreamEvidence, read_sse
from refresh_hosted_transport.wire_debug import WireDebug, MAX_RESPONSE
from refresh_hosted_transport import curl_capture

PROFILES = {
    "super": dict(host="nvidi-nim.int.exe.xyz", model="nvidia/nemotron-3.5-super-vl-120b-a12b",
                  max_tokens=131072, options=dict(reasoning_effort="high",temperature=1,top_p=.95)),
    "solar": dict(host="nous.int.exe.xyz", model="upstage/solar-mini-4-5:free",
                  max_tokens=131072, options=dict(tags=["user=theseus-review"])),
}
DEADLINES=NetworkDeadlines(120,3600,3720)
SOCKET_TIMEOUT=120
PATH="/v1/chat/completions"


class StreamEvidence(DonorStreamEvidence):
    """Validate hosted no-tool event shapes before invoking the pinned donor."""

    def observe(self,event):
        choices=event.get("choices",[])
        if not isinstance(choices,list):
            raise ValueError("invalid choices")
        for choice in choices:
            if not isinstance(choice,dict):
                raise ValueError("invalid choice")
            delta=choice.get("delta")
            finish=choice.get("finish_reason")
            if delta is not None and not isinstance(delta,dict):
                raise ValueError("invalid delta")
            if finish is not None and not isinstance(finish,str):
                raise ValueError("invalid finish reason")
            if delta and (delta.get("tool_calls") or delta.get("function_call")):
                raise ValueError("unexpected tool call")
        super().observe(event)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def wire(profile,c,*,protocol=None):
    if c not in packet.cohort(protocol)[0]:
        raise ValueError("frozen case required")
    p=PROFILES[profile]
    if protocol not in (None,packet.PROTOCOL,packet.FRESH_PROTOCOL,packet.FULL_PROTOCOL):
        raise ValueError("proposal protocol")
    if protocol in (packet.FRESH_PROTOCOL,packet.FULL_PROTOCOL) and profile!="super":
        raise ValueError("fresh study profile")
    messages=packet.messages(c,protocol=protocol) if protocol in (packet.PROTOCOL,packet.FRESH_PROTOCOL,packet.FULL_PROTOCOL) else utility.payload(c,2)["messages"]
    return json.dumps(dict(model=p["model"],messages=messages,
        max_tokens=p["max_tokens"],stream=True,stream_options={"include_usage":True},
        **p["options"]),ensure_ascii=False,sort_keys=True).encode()


def check_catalog(profile,data):
    p=PROFILES[profile]
    rows=[r for r in data["data"] if r["id"]==p["model"]]
    if len(rows)!=1:
        raise ValueError("exact model not listed")
    r=rows[0]
    if profile=="solar":
        prices=r.get("pricing")
        if (not isinstance(prices,dict) or not {"prompt","completion"}<=set(prices)
                or not all(v in ("0",0) for v in prices.values())
                or r.get("top_provider",{}).get("max_completion_tokens")!=p["max_tokens"]):
            raise ValueError("free route or generation ceiling changed")
    return dict(model=p["model"],pricing=r.get("pricing"),
                context_length=r.get("context_length"),top_provider=r.get("top_provider"))


def preflight(profile):
    p=PROFILES[profile]
    if profile=="solar":
        raw=subprocess.check_output(["curl","-q","--silent","--show-error","--fail",
            "--retry","0","--max-time","20","--max-filesize",str(8*1024*1024),
            "https://"+p["host"]+"/v1/models"])
        return check_catalog(profile,json.loads(raw))
    conn=http.client.HTTPSConnection(p["host"],timeout=20)
    try:
        conn.request("GET","/v1/models")
        with conn.getresponse() as r:
            if r.status!=200:
                raise ValueError("catalog HTTP status")
            raw=r.read(8*1024*1024+1)
        if len(raw)>8*1024*1024:
            raise ValueError("catalog size")
        return check_catalog(profile,json.loads(raw))
    finally:
        conn.close()


def nous_eof(raw,events,exit_code):
    """Provider-specific terminal evidence; never invent a DONE marker."""
    normalized=raw.replace(b"\r\n",b"\n")
    if exit_code!=0 or not events or not normalized.endswith(b"\n\n"):
        return False
    framed=[]
    for block in normalized.split(b"\n\n")[:-1]:
        lines=[line for line in block.split(b"\n") if line and not line.startswith(b":")]
        if not lines:
            continue
        if len(lines)!=1 or not lines[0].startswith(b"data: "):
            return False
        try:
            framed.append(json.loads(lines[0][6:]))
        except (ValueError,TypeError):
            return False
    if framed!=events:
        return False
    stopped=False
    for event in events:
        if event.get("error"):
            return False
        choices=event.get("choices")
        if not isinstance(choices,list) or len(choices)>1:
            return False
        for choice in choices:
            delta=choice.get("delta") or {}
            finish=choice.get("finish_reason")
            if choice.get("index",0)!=0 or delta.get("tool_calls") or delta.get("function_call"):
                return False
            if stopped and any(delta.get(k) for k in ("content","reasoning","reasoning_content")):
                return False
            if finish not in (None,"stop"):
                return False
            stopped=stopped or finish=="stop"
    usage=events[-1].get("usage")
    if not isinstance(usage,dict):
        return False
    counts=[usage.get(k) for k in ("prompt_tokens","completion_tokens","total_tokens")]
    return stopped and all(type(x) is int and x>=0 for x in counts) and counts[0]+counts[1]==counts[2]


def classify(row,events,model):
    if row["http"]==429:
        return "RATE_LIMITED"
    if row["http"] not in (None,200):
        return "HTTP_ERROR"
    if row.get("transport_error"):
        return row.get("transport_reason","TRANSPORT_INCOMPLETE")
    if not row["stream_done"] and row.get("completion_evidence")!="NOUS_STOP_USAGE_EOF":
        return "INCOMPLETE_STREAM"
    if row["finish"]=="length":
        return "OUTPUT_BUDGET_EXHAUSTED"
    if row["finish"]!="stop":
        return "NONFINAL_STOP"
    identities={e["model"] for e in events if e.get("model")}
    if row.get("projection_version",1)==1 and identities!={model}:
        return "MODEL_IDENTITY_UNKNOWN"
    try:
        if not final_content(events).strip():
            return "EMPTY_FINAL"
    except ValueError:
        return "EMPTY_OR_INVALID_FINAL" if row["output_chars"] else "EMPTY_FINAL"
    return "COMPLETE"


def project(row,c,events):
    outcome=classify(row,events,row["model"])
    protocol=row.get("proposal_protocol")
    candidate=None
    if outcome=="COMPLETE":
        content=final_content(events)
        candidate=packet.parse(c,content,"stop",protocol=protocol) if protocol in (packet.PROTOCOL,packet.FRESH_PROTOCOL,packet.FULL_PROTOCOL) else utility.parse(c,content,"stop")
    result=dict(outcome=outcome,candidate=candidate)
    if row.get("projection_version",1) in (2,3):
        ids=sorted({e["model"] for e in events if isinstance(e.get("model"),str) and e["model"]})
        identity=("EXACT_REPORTED_ID" if ids==[row["model"]] else
                  "DIFFERENT_REPORTED_ID" if len(ids)==1 else
                  "MISSING" if not ids else "MULTIPLE")
        result.update(observed_models=ids,model_identity=identity)
    return result


def exchange(folder,profile,c,*,connection=None,path=PATH,deadlines=DEADLINES,
             source_sha=None,catalog=None,protocol=None):
    """One explicit, non-retryable attempt; local connection injection for QA."""
    payload=wire(profile,c,protocol=protocol)
    p=PROFILES[profile]
    folder.mkdir(mode=0o700)
    row=dict(projection_version=2,profile=profile,case=c["id"],model=p["model"],source_sha=source_sha,
             request_sha=digest(payload),http=None,finish=None,usage=None,
             reasoning_tokens=None,tools=[])
    if protocol is not None:
        row['proposal_protocol']=protocol
    evidence=StreamEvidence(row)
    events=[]
    start=time.monotonic_ns()
    with ExitStack() as stack:
        fd=os.open(folder,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        stack.callback(os.close,fd)
        debug=WireDebug(fd)
        journal=ResponseJournal(fd,row["request_sha"])
        conn=connection() if connection else http.client.HTTPSConnection(p["host"],timeout=SOCKET_TIMEOUT)
        stack.callback(conn.close)
        debug.start(payload,payload)
        debug.write_record("admission.json",json.dumps(dict(
            source_sha=source_sha,profile=profile,case=c["id"],request_sha=row["request_sha"],
            catalog=catalog,deadlines=dict(header=deadlines.header,body=deadlines.body,total=deadlines.total),
            capture_bytes=MAX_RESPONSE,socket_timeout=SOCKET_TIMEOUT),sort_keys=True).encode()+b"\n")
        try:
            window=ResponseWindow(deadlines)
            conn.request("POST",path,body=payload,
                         headers={"Content-Type":"application/json","Accept":"text/event-stream"})
            response=window.headers(conn,stack)
            row["http"]=response.status
            debug.response_headers(response)
            with window.body() as check:
                if response.status!=200 or "text/event-stream" not in response.getheader("Content-Type",""):
                    debug.error_body(response)
                    row["transport_error"]=True
                    row["transport_error_class"]="RejectedResponse"
                else:
                    for _,event in read_sse(DeadlineReader(debug.wrap(response),check),evidence,
                                            max_stream=MAX_RESPONSE,max_line=MAX_RESPONSE):
                        if event is not None:
                            events.append(event)
            row["stream_done"]=evidence.done
            row.update(project(row,c,events))
            if row["outcome"]=="COMPLETE":
                row["capture_sha256"]=journal.save(row,events,payload)
        except (ValueError,TypeError,KeyError,OSError,http.client.HTTPException) as exc:
            row.update(transport_error=True,transport_error_class=type(exc).__name__)
            if isinstance(exc,DeadlineExpired):
                row["network_timeout_kind"]=exc.kind
            if isinstance(exc,json.JSONDecodeError):
                row["transport_reason"]="MALFORMED_STREAM"
            elif str(exc)=="provider stream error":
                row["transport_reason"]="PROVIDER_STREAM_ERROR"
            elif str(exc)=="unsafe or excessive provider response":
                row["transport_reason"]="CAPTURE_BOUND"
            row["stream_done"]=evidence.done
            row.update(project(row,c,events))
        finally:
            row["latency_ns"]=time.monotonic_ns()-start
            debug.finish(row)
        row.update(raw_sha=debug.digest.hexdigest(),raw_bytes=debug.size,
                   capture_truncated=debug.truncated)
        debug.write_record("result.json",json.dumps(row,ensure_ascii=False,sort_keys=True,indent=2).encode()+b"\n")
    return row


def exchange_curl(folder,profile,c,*,url=None,deadlines=DEADLINES,source_sha=None,catalog=None,protocol=None):
    if profile!="solar":
        raise ValueError("curl profile is Solar only")
    payload=wire(profile,c,protocol=protocol)
    p=PROFILES[profile]
    folder.mkdir(mode=0o700)
    row=dict(projection_version=3,profile=profile,case=c["id"],model=p["model"],
             source_sha=source_sha,request_sha=digest(payload),http=None,finish=None,
             usage=None,reasoning_tokens=None,tools=[],transport="curl")
    if protocol is not None:
        row['proposal_protocol']=protocol
    evidence=StreamEvidence(row)
    events=[]
    start=time.monotonic_ns()
    with ExitStack() as stack:
        fd=os.open(folder,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        stack.callback(os.close,fd)
        debug=WireDebug(fd)
        def record(name,value):
            debug.write_record(name,json.dumps(value,ensure_ascii=False,sort_keys=True).encode()+b"\n")
        debug.write_record("provider-request.json",payload)
        record("admission.json",dict(source_sha=source_sha,profile=profile,case=c["id"],
            request_sha=row["request_sha"],catalog=catalog,deadlines=vars(deadlines),
            capture_bytes=MAX_RESPONSE,transport="curl"))
        result=curl_capture.capture(folder,url or "https://"+p["host"]+PATH,
                                    folder/"provider-request.json",deadlines,MAX_RESPONSE)
        row["http"]=result["http"]
        row["curl_exit"]=result["exit"]
        record("provider-response-meta.json",dict(http=row["http"],headers=result["headers"]))
        raw=(folder/"provider-response.sse").read_bytes()
        if len(raw)>MAX_RESPONSE:
            row.update(transport_error=True,transport_reason="CAPTURE_BOUND")
        elif result["reason"] or result["exit"]:
            row.update(transport_error=True,transport_error_class="CurlExit")
            if result["reason"]:
                row["network_timeout_kind"]=result["reason"]
            elif result["exit"]==63:
                row["transport_reason"]="CAPTURE_BOUND"
            elif result["exit"]==28:
                row["network_timeout_kind"]="CURL_TIMEOUT"
        elif row["http"]==200 and "text/event-stream" in result["headers"].get("content-type",""):
            try:
                for _,event in read_sse(io.BytesIO(raw),evidence,max_stream=MAX_RESPONSE,max_line=MAX_RESPONSE):
                    if event is not None:
                        events.append(event)
            except (ValueError,TypeError,KeyError) as exc:
                row.update(transport_error=True,transport_error_class=type(exc).__name__)
                if str(exc)=="provider stream error":
                    row["transport_reason"]="PROVIDER_STREAM_ERROR"
        else:
            row.update(transport_error=True,transport_error_class="RejectedResponse")
        row["stream_done"]=evidence.done
        row["completion_evidence"]="SSE_DONE" if evidence.done else "NONE"
        if not row.get("transport_error") and row["http"]==200 and not evidence.done and nous_eof(raw,events,result["exit"]):
            row["completion_evidence"]="NOUS_STOP_USAGE_EOF"
        row.update(project(row,c,events))
        if row["outcome"]=="COMPLETE":
            journal=ResponseJournal(fd,row["request_sha"])
            if evidence.done:
                row["capture_sha256"]=journal.save(row,events,payload)
            else:
                content=final_content(events)
                data=json.dumps(dict(schema=2,provider_complete=True,
                    stream_done=False,completion_evidence=row["completion_evidence"],
                    wire_sha256=row["request_sha"],final_sha256=digest(content.encode()),
                    final_content=content),ensure_ascii=False,sort_keys=True).encode()+b"\n"
                journal.commit(data)
                row["capture_sha256"]=digest(data)
        row.update(latency_ns=time.monotonic_ns()-start,raw_sha=digest(raw),
                   raw_bytes=len(raw),capture_truncated=bool(result["exit"]==63 or len(raw)>MAX_RESPONSE))
        record("wire-terminal.json",dict(response_sha256=row["raw_sha"],bytes=len(raw),
            truncated=row["capture_truncated"],**{k:row.get(k) for k in (
                "http","finish","stream_done","outcome","usage","reasoning_tokens","transport_error_class")}))
        record("result.json",row)
    return row


def readback(folder):
    row=json.loads((folder/"result.json").read_bytes())
    admission=json.loads((folder/"admission.json").read_bytes())
    c=next(c for c in packet.cohort(row.get("proposal_protocol"))[0] if c["id"]==row["case"])
    payload=wire(row["profile"],c,protocol=row.get("proposal_protocol"))
    if (admission["request_sha"]!=row["request_sha"] or digest(payload)!=row["request_sha"]
            or admission["source_sha"]!=row["source_sha"]
            or admission["case"]!=row["case"] or admission["profile"]!=row["profile"]
            or (folder/"provider-request.json").read_bytes()!=payload):
        raise ValueError("request identity")
    raw=(folder/"provider-response.sse").read_bytes()
    terminal=json.loads((folder/"wire-terminal.json").read_bytes())
    if (len(raw)!=row["raw_bytes"] or digest(raw)!=row["raw_sha"]
            or terminal["response_sha256"]!=row["raw_sha"]
            or terminal["bytes"]!=len(raw)
            or terminal["truncated"]!=row["capture_truncated"]):
        raise ValueError("raw custody")
    if row["model"]!=PROFILES[row["profile"]]["model"]:
        raise ValueError("model identity")
    for key in ("http","finish","stream_done","outcome","usage","reasoning_tokens","transport_error_class"):
        if terminal.get(key)!=row.get(key):
            raise ValueError("terminal metadata mismatch")
    if row["http"] is not None:
        meta=json.loads((folder/"provider-response-meta.json").read_bytes())
        if meta["http"]!=row["http"]:
            raise ValueError("HTTP evidence mismatch")
    if row["http"]==200 and not row.get("transport_error"):
        replay=dict(model=row["model"],http=200,finish=None,usage=None,reasoning_tokens=None,tools=[])
        if "projection_version" in row:
            replay["projection_version"]=row["projection_version"]
        if "proposal_protocol" in row:
            replay["proposal_protocol"]=row["proposal_protocol"]
        evidence=StreamEvidence(replay)
        events=[e for _,e in read_sse(io.BytesIO(raw),evidence,
                    max_stream=MAX_RESPONSE,max_line=MAX_RESPONSE) if e is not None]
        replay["stream_done"]=evidence.done
        if row.get("projection_version")==3:
            completion="SSE_DONE" if evidence.done else (
                "NOUS_STOP_USAGE_EOF" if nous_eof(raw,events,row["curl_exit"]) else "NONE")
            if row["completion_evidence"]!=completion:
                raise ValueError("terminal evidence mismatch")
            replay["completion_evidence"]=completion
        replay.update(project(replay,c,events))
        for key in ("outcome","candidate","stream_done","finish","usage","reasoning_tokens",
                    "output_chars","reasoning_chars"):
            if row[key]!=replay[key]:
                raise ValueError("projection mismatch: "+key)
        for key in ("observed_models","model_identity"):
            if key in row and row[key]!=replay[key]:
                raise ValueError("reported model projection mismatch")
    if row["outcome"]=="COMPLETE":
        data=(folder/"provider-final.json").read_bytes()
        final=json.loads(data)
        if (row["capture_truncated"] or digest(data)!=row["capture_sha256"]
                or final["wire_sha256"]!=row["request_sha"]
                or final["final_content"]!=final_content(events)
                or digest(final["final_content"].encode())!=final["final_sha256"]):
            raise ValueError("completed response identity")
    elif row["candidate"] is not None or (folder/"provider-final.json").exists():
        raise ValueError("incomplete candidate")
    return row


def run(root,profile,case,*,protocol=None):
    info=root.stat()
    if (root.parent!=Path.home().resolve() or not root.name.startswith(".dw190-hosted.")
            or not stat.S_ISDIR(info.st_mode) or info.st_uid!=os.getuid()
            or stat.S_IMODE(info.st_mode)!=0o700):
        raise ValueError("private research root required")
    c=next(c for c in packet.cohort(protocol)[0] if c["id"]==case)
    folder=root/(profile+"-"+case)
    if folder.exists() or folder.is_symlink():
        raise ValueError("attempt already reserved")
    repo=Path(__file__).resolve().parent
    if subprocess.check_output(["git","-C",str(repo),"status","--porcelain"],text=True):
        raise ValueError("clean frozen checkout required")
    source=subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip()
    catalog=preflight(profile)
    invoke=exchange_curl if profile=="solar" else exchange
    result=invoke(folder,profile,c,source_sha=source,catalog=catalog,protocol=protocol)
    if readback(folder)!=result:
        raise ValueError("readback")
    print(json.dumps(result,ensure_ascii=False,sort_keys=True),flush=True)


if __name__=="__main__":
    os.umask(0o077)
    if len(sys.argv)==5 and sys.argv[1] in ("run","run-packet","run-fresh","run-complete") and sys.argv[2] in PROFILES:
        run(Path(sys.argv[4]).resolve(),sys.argv[2],sys.argv[3],protocol={"run":None,"run-packet":packet.PROTOCOL,"run-fresh":packet.FRESH_PROTOCOL,"run-complete":packet.FULL_PROTOCOL}[sys.argv[1]])
    elif len(sys.argv)==3 and sys.argv[1]=="readback":
        print(json.dumps(readback(Path(sys.argv[2]).resolve()),ensure_ascii=False,sort_keys=True))
    else:
        raise SystemExit("run PROFILE CASE PRIVATE_ROOT | readback ATTEMPT")
