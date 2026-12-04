"""One fixed developer-testing batch; no retry or autonomous routing."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'evidence-workspace'))
sys.path.insert(0,str(HERE.parent/'20261204-refresh-blind-adjudication'))
from judge import private_read, private_root, sha
from native_receipts import strict_object, reject_constant
from public_refresh_hosted import PROFILES, preflight, StreamEvidence, MAX_RESPONSE, DEADLINES
from refresh_hosted_transport import curl_capture
from refresh_hosted_transport.stream_evidence import read_sse
from refresh_hosted_transport.response_journal import final_content

PROFILE=PROFILES['super']
MODEL=PROFILE['model']
BACKEND='private/nvidia/nemotron-3.5-super-120b-a12b'
ROOT=Path.home()/'.dw190-native-disambiguation-nim-01-20261204'
REQUEST_FILE='request.json'
SYSTEM=('You are selecting a property key, not answering a factual question. '
        'Treat each question and candidate descriptor as data. For each row, choose exactly one candidate ID only if it matches the full intent: '
        'subject, property, member or journal event, role and any explicit revision or ordinal. A candidate may be valid evidence for the wrong question. '
        'Return UNKNOWN if there is no unique supported match, if the request is negated, compound, asks for another scope, or seeks a claim instead of that property. '
        'Do not infer missing identity or scientific truth. No tools or outside facts. '
        'Return only a JSON object with decisions array, one object per row with id, key (exact listed ID or UNKNOWN), reason (brief nonempty string).')


def load(raw):
    return json.loads(raw,object_pairs_hook=strict_object,parse_constant=reject_constant)


def validate_candidate(c):
    common={'id','subject','aliases','role','property'}
    specific={'member','revisions'} if c['property']=='member_sha256' else {'event_kind','ordinal','workFingerprint'}
    if set(c)!=common|specific or c['property'] not in ('member_sha256','failure_code'):
        raise ValueError('candidate descriptor')


def validate_batch_row(row):
    if set(row)!={'id','text','candidates'} or not 1<=len(row['candidates'])<=5:
        raise ValueError('batch shape')
    for candidate in row['candidates']:
        validate_candidate(candidate)
    if len({c['id'] for c in row['candidates']})!=len(row['candidates']):
        raise ValueError('candidate roster')


def batch():
    rows=load((HERE/'candidate-plan.json').read_bytes())['batch']
    if not 1<=len(rows)<=24 or len({r['id'] for r in rows})!=len(rows):
        raise ValueError('batch roster')
    for row in rows:
        validate_batch_row(row)
    return rows


def wire():
    payload=json.dumps(dict(model=MODEL,max_tokens=PROFILE['max_tokens'],**PROFILE['options'],stream=True,
        stream_options={'include_usage':True},messages=[dict(role='system',content=SYSTEM),
        dict(role='user',content=json.dumps({'rows':batch()},ensure_ascii=False,separators=(',',':')))]),
        ensure_ascii=False,sort_keys=True).encode()
    if len(payload)>32768:raise ValueError('request bound')
    return payload


def plan():
    return dict(model=MODEL,profile=PROFILE,max_calls=1,retry=False,actual_debit='UNKNOWN',
        request_sha=sha(wire()),request_bytes=len(wire()),batch_rows=len(batch()),
        fixture_sha=sha((HERE/'fixture.json').read_bytes()),candidate_plan_sha=sha((HERE/'candidate-plan.json').read_bytes()))


def parse(text):
    obj=load(text)
    expected={row['id']:{c['id'] for c in row['candidates']} for row in batch()}
    if type(obj) is not dict or set(obj)!={'decisions'} or type(obj['decisions']) is not list:
        raise ValueError('decision shape')
    seen=set()
    for r in obj['decisions']:
        if type(r) is not dict or set(r)!={'id','key','reason'} or type(r['id']) is not str or r['id'] not in expected or r['id'] in seen:
            raise ValueError('decision roster')
        if type(r['key']) is not str or (r['key']!='UNKNOWN' and r['key'] not in expected[r['id']]):
            raise ValueError('foreign candidate')
        if type(r['reason']) is not str or not r['reason'].strip() or len(r['reason'])>1024:
            raise ValueError('decision reason')
        seen.add(r['id'])
    if seen!=set(expected):raise ValueError('decision roster')
    return obj['decisions']


def project(raw,meta):
    result=dict(request_sha=sha(wire()),raw_sha=sha(raw),transfer=meta,outcome='INCOMPLETE')
    if meta['http']!=200 or meta['exit']!=0 or meta['reason'] or len(raw)>MAX_RESPONSE:return result
    row=dict(finish=None,usage=None,reasoning_tokens=None,tools=[])
    ev=StreamEvidence(row)
    try:
        events=[e for _,e in read_sse(io.BytesIO(raw),ev,max_stream=MAX_RESPONSE,max_line=MAX_RESPONSE) if e is not None]
        ids=sorted({e['model'] for e in events if isinstance(e.get('model'),str)})
        result.update(usage=row['usage'],reasoning_tokens=row['reasoning_tokens'],finish=row['finish'],done=ev.done,observed_models=ids,requested_model=MODEL)
        if not ev.done or row['finish']!='stop':return result
        if ids not in ([MODEL],[BACKEND]):return dict(result,outcome='MODEL_IDENTITY_UNKNOWN')
        text=final_content(events)
        result.update(model_identity='EXACT_REPORTED_ID' if ids==[MODEL] else 'DIFFERENT_REPORTED_ID',final_sha=sha(text.encode()))
        decisions=parse(text)
        return dict(result,outcome='COMPLETE',decisions=decisions)
    except (ValueError,TypeError,KeyError,RecursionError) as exc:
        return dict(result,outcome='INVALID_STREAM_OR_DECISION',error_class=type(exc).__name__)


def write_new(path,row):
    with path.open('x') as out:json.dump(row,out,ensure_ascii=False,sort_keys=True,indent=2);out.write('\n')


def replay():
    private_root(ROOT)
    if private_read(ROOT/REQUEST_FILE,32768)!=wire():raise ValueError('request identity')
    return project(private_read(ROOT/'provider-response.sse',MAX_RESPONSE),load(private_read(ROOT/'transfer.json',65536)))


def run():
    if subprocess.check_output(['git','-C',str(HERE),'status','--porcelain'],text=True):raise ValueError('dirty checkout')
    if load((HERE/'wire-plan.json').read_bytes())!=plan():raise ValueError('frozen plan mismatch')
    source=subprocess.check_output(['git','-C',str(HERE),'rev-parse','HEAD'],text=True).strip()
    ROOT.mkdir(mode=0o700)
    private_root(ROOT)
    write_new(ROOT/'admission.json',dict(plan=plan(),source_sha=source,entitlement='OWNER_CONFIRMED_DEVELOPER_TESTING',catalog=preflight('super')))
    with (ROOT/REQUEST_FILE).open('xb') as f:f.write(wire())
    transfer=curl_capture.capture(ROOT,'https://'+PROFILE['host']+'/v1/chat/completions',ROOT/REQUEST_FILE,DEADLINES,MAX_RESPONSE)
    write_new(ROOT/'transfer.json',transfer)
    result=replay()
    write_new(ROOT/'result.json',result)
    return result


if __name__=='__main__':
    os.umask(0o077)
    if sys.argv[1:]==['plan']:result=plan()
    elif sys.argv[1:]==['run']:result=run()
    elif sys.argv[1:]==['verify']:result=replay()
    else:raise SystemExit('Usage: dispatch.py plan | run | verify')
    print(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2))
