"""Bounded diagnostic projection; provider attribution is reported evidence."""
import json
import math

LIMIT=65536
ORIGINS=("provider","openrouter")
CODES=("admission_queue_timeout",)
SOURCES=("upstream_provider_shared_pool",)
PROVIDERS=("Particle AI",)
LOCAL_REASONS=("HEADER_TIMEOUT","BODY_TIMEOUT","TOTAL_TIMEOUT","HEADER_CAPTURE_BOUND")


def allowed(value,values):
    return value if isinstance(value,str) and value in values else None


def retry_seconds(value):
    if isinstance(value,str) and value.isascii() and value.isdecimal() and len(value)<=8:
        value=int(value)
    return value if type(value) is int and 0<=value<=86400 else None


def unique_object(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key]=value
    return result


def metadata(raw):
    if len(raw)>LIMIT:
        return {}
    try:
        obj=json.loads(raw,object_pairs_hook=unique_object)
        error=obj.get("error",{})
        meta=error.get("metadata",{})
        return meta if type(meta) is dict else {}
    except (ValueError,TypeError,AttributeError,RecursionError):
        return {}


def diagnose(raw,transfer,*,origin=None):
    origin=allowed(origin,ORIGINS)
    http=transfer.get("http")
    exit_code=transfer.get("exit")
    reason=transfer.get("reason")
    meta=metadata(raw) if http==429 else {}
    code=allowed(meta.get("provider_error_code"),CODES)
    source=allowed(meta.get("limit_source"),SOURCES)
    provider=allowed(meta.get("provider_name"),PROVIDERS)
    retry=retry_seconds(meta.get("retry_after_seconds"))
    if retry is None:
        retry=retry_seconds(transfer.get("headers",{}).get("retry-after"))
    if reason is not None or exit_code!=0:
        state="LOCAL_CAPTURE_FAILURE"
    elif http==200:
        state="HTTP_SUCCESS_TERMINAL_UNASSESSED"
    elif origin=="provider":
        state=("PROVIDER_REPORTED_ADMISSION_TIMEOUT" if http==429 and
               code=="admission_queue_timeout" and source=="upstream_provider_shared_pool"
               else "PROVIDER_REPORTED_HTTP_ERROR")
    elif origin=="openrouter":
        state="ROUTER_REPORTED_HTTP_ERROR"
    else:
        state="HTTP_ERROR_ORIGIN_UNKNOWN"
    total=transfer.get("seconds")
    row=dict(classification=state,http=http if type(http) is int else None,
        curl_exit=exit_code if type(exit_code) is int else None,
        local_reason=allowed(reason,LOCAL_REASONS),reported_origin=origin,
        reported_provider=provider,provider_error_code=code,limit_source=source,
        retry_after_seconds=retry,total_seconds=total if type(total) in (float,int)
        and math.isfinite(total) and total>=0 else None,
        connect_seconds=None,tls_seconds=None,first_header_seconds=None,
        first_sse_seconds=None,provider_execution="UNKNOWN")
    phases=transfer.get("phases")
    if type(phases) is dict:
        for key in ("connect_seconds","tls_seconds","first_byte_seconds",
                    "first_header_seconds","first_sse_seconds","curl_total_seconds"):
            value=phases.get(key)
            row[key]=value if type(value) in (float,int) and math.isfinite(value) and value>0 else None
        row["phase_observation"]="POLL_UPPER_BOUND"
    return row


def header_origin(raw,expected_http):
    """Use only the last complete non-informational HTTP header block."""
    if len(raw)>LIMIT:
        return None
    status=None
    origins=[]
    for block in raw.replace(b"\r\n",b"\n").split(b"\n\n")[:-1]:
        lines=block.split(b"\n")
        fields=lines[0].split()
        if len(fields)<2 or not fields[0].startswith(b"HTTP/") or len(fields[1])!=3 or not fields[1].isdigit():
            continue
        if not 200<=int(fields[1])<=599:
            continue
        status=int(fields[1])
        origins=[]
        for line in lines[1:]:
            name,sep,value=line.partition(b":")
            if sep and name.lower()==b"x-openrouter-error-origin":
                origins.append(value.strip().decode("latin1"))
    if status==expected_http and len(origins)==1:
        return allowed(origins[0],ORIGINS)
    return None
