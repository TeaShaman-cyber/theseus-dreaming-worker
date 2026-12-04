"""Native curl capture for the previously qualified Nous client route."""
import re
import subprocess
import time

HEADER_LIMIT=65536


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


def capture(folder,url,request,deadlines,max_bytes):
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
    with (folder/"curl-stderr.txt").open("xb") as err:
        proc=subprocess.Popen(args,stdout=subprocess.DEVNULL,stderr=err)
        try:
            while proc.poll() is None:
                now=time.monotonic()
                try:
                    status,_=headers(header)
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
        status,meta=headers(header)
    except ValueError:
        status,meta=None,{}
        reason="HEADER_CAPTURE_BOUND"
    return dict(http=status,headers=meta,exit=code,reason=reason,
                bytes=raw.stat().st_size,seconds=time.monotonic()-start)
