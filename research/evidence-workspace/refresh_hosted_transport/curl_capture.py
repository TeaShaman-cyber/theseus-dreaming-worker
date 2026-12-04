"""Native curl capture for the previously qualified Nous client route."""
from contextlib import ExitStack
import json
import math
import re
import subprocess
import time

HEADER_LIMIT=65536
TIMING_PREFIX_LIMIT=65536
WRITE_OUT="%{time_connect} %{time_appconnect} %{time_starttransfer} %{time_total}"


def native_timings(path):
    with path.open("rb") as handle:
        fields=handle.read(257).split()
    if len(fields)!=4:
        return {}
    try:
        values=[float(field) for field in fields]
    except ValueError:
        return {}
    keys=("connect_seconds","tls_seconds","first_byte_seconds","curl_total_seconds")
    return {key:value for key,value in zip(keys,values) if math.isfinite(value) and value>0}


def first_data_observed(path):
    if not path.exists():
        return False
    try:
        with path.open("rb") as handle:
            prefix=handle.read(TIMING_PREFIX_LIMIT)
    except OSError:
        return False
    for line in prefix.split(b"\n")[:-1]:
        if not line.startswith(b"data: "):
            continue
        try:
            event=json.loads(line[6:])
        except (ValueError,RecursionError):
            continue
        if isinstance(event,dict) and not event.get("error"):
            return True
    return False


def observe_phases(header,raw,start,phases):
    status,meta=headers(header)
    if status is not None:
        phases.setdefault("first_header_seconds",time.monotonic()-start)
    if (status==200 and "text/event-stream" in meta.get("content-type", "").lower()
            and "first_sse_seconds" not in phases and first_data_observed(raw)):
        phases["first_sse_seconds"]=time.monotonic()-start
    return status


def headers(path):
    if not path.exists():
        return None,{}
    with path.open("rb") as f:
        data=f.read(HEADER_LIMIT+1)
    if len(data)>HEADER_LIMIT:
        raise ValueError("header custody bound")
    result=(None,{})
    for block in data.replace(b"\r\n",b"\n").split(b"\n\n")[:-1]:
        lines=block.split(b"\n")
        match=re.match(rb"HTTP/\S+ (\d{3})(?: |$)",lines[0])
        if not match or int(match[1])<200:
            continue
        selected={}
        for line in lines[1:]:
            name,sep,value=line.partition(b":")
            if sep and name.lower() in (b"content-type",b"content-length",b"retry-after",b"x-request-id"):
                selected[name.decode().lower()]=value.decode("latin1").strip()
        result=int(match[1]),selected
    return result


def capture(folder,url,request,deadlines,max_bytes,*,phase_timing=False):
    raw=folder/"provider-response.sse"
    header=folder/"curl-headers.txt"
    args=["curl","-q","--silent","--show-error","--no-buffer","--retry","0",
          "--max-redirs","0","--suppress-connect-headers",
          "--connect-timeout",str(deadlines.header),"--max-time",str(deadlines.total),
          "--max-filesize",str(max_bytes),"--dump-header",str(header),
          "--output",str(raw),"--header","Content-Type: application/json",
          "--header","Accept: text/event-stream","--data-binary","@"+str(request),url]
    start=time.monotonic()
    body_start=None
    reason=None
    phases={}
    timing_path=folder/"curl-timings.txt"
    timing=None
    with ExitStack() as stack:
        err=stack.enter_context((folder/"curl-stderr.txt").open("xb"))
        if phase_timing:
            try:
                timing=stack.enter_context(timing_path.open("xb"))
            except OSError:
                pass
        if timing is not None:
            args[2:2]=["--write-out",WRITE_OUT]
        proc=subprocess.Popen(args,stdout=timing if timing is not None else subprocess.DEVNULL,stderr=err)
        try:
            while proc.poll() is None:
                now=time.monotonic()
                try:
                    status=observe_phases(header,raw,start,phases) if phase_timing else headers(header)[0]
                except ValueError:
                    reason="HEADER_CAPTURE_BOUND"
                    break
                if status is not None and body_start is None:
                    body_start=now
                if now-start>=deadlines.total:
                    reason="TOTAL_TIMEOUT"
                elif body_start is None and now-start>=deadlines.header:
                    reason="HEADER_TIMEOUT"
                elif body_start is not None and now-body_start>=deadlines.body:
                    reason="BODY_TIMEOUT"
                if reason:
                    break
                time.sleep(.05)
        finally:
            if proc.poll() is None:
                proc.kill()
            code=proc.wait()
    raw.touch(exist_ok=True)
    try:
        if phase_timing:
            observe_phases(header,raw,start,phases)
        status,meta=headers(header)
    except ValueError:
        status,meta=None,{}
        reason="HEADER_CAPTURE_BOUND"
    if timing is not None:
        try:
            phases.update(native_timings(timing_path))
        except OSError:
            pass
    result=dict(http=status,headers=meta,exit=code,reason=reason,
                bytes=raw.stat().st_size,seconds=time.monotonic()-start)
    if phase_timing:
        result["phases"]=phases
    return result
