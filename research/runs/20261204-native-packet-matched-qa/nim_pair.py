"""Independent, one-shot NIM developer-testing matched diagnostic."""
import json
import os
from pathlib import Path
import subprocess
import sys

import matched as m
from matched_pair import write_new
from public_refresh_hosted import PROFILES, preflight

HERE=Path(__file__).resolve().parent
ROOT=Path.home()/'.dw190-matched-nim-01-20261204'
PROFILE=PROFILES['super']
MODEL=PROFILE['model']
BACKEND='private/nvidia/nemotron-3.5-super-120b-a12b'
ORDER=('compact','expanded')
URL='https://'+PROFILE['host']+'/v1/chat/completions'


def wire(arm):
    row=json.loads(m.wire(arm))
    row.pop('provider')
    row.update(model=MODEL,max_tokens=PROFILE['max_tokens'],**PROFILE['options'])
    return json.dumps(row,ensure_ascii=False,sort_keys=True).encode()


def plan():
    return dict(model=MODEL,backend_observed_previously=BACKEND,order=list(ORDER),
        max_calls=2,retry=False,profile=PROFILE,original_plan_sha=m.j.sha((HERE/'plan.json').read_bytes()),
        requests={arm:dict(bytes=len(wire(arm)),sha256=m.j.sha(wire(arm))) for arm in ORDER})


def project(arm,raw,meta):
    return m.project(arm,raw,meta,payload=wire(arm),requested_model=MODEL,accepted_backend=BACKEND)


def replay(arm):
    root=ROOT/arm
    m.j.private_root(ROOT)
    m.j.private_root(root)
    if m.j.private_read(root/'request.json',1024*1024)!=wire(arm):
        raise ValueError('request identity')
    return project(arm,m.j.private_read(root/'provider-response.sse',m.j.MAX_RESPONSE),
        json.loads(m.j.private_read(root/'transfer.json',65536)))


def run(arm,source):
    if arm=='compact':
        ROOT.mkdir(mode=0o700)
        write_new(ROOT/'pair-start.json',dict(plan=plan(),source_sha=source))
    else:
        m.j.private_root(ROOT)
        start=json.loads(m.j.private_read(ROOT/'pair-start.json',65536))
        if start!=dict(plan=plan(),source_sha=source):
            raise ValueError('pair identity')
        prior=replay('compact')
        stored=json.loads(m.j.private_read(ROOT/'compact'/'result.json',65536))
        if prior!=stored or prior['outcome']!='COMPLETE':
            raise ValueError('compact incomplete')
    root=ROOT/arm
    root.mkdir(mode=0o700)
    guard=preflight('super')
    write_new(root/'admission.json',dict(catalog=guard,source_sha=source,profile=PROFILE,
        entitlement='OWNER_CONFIRMED_DEVELOPER_TESTING',actual_debit='UNKNOWN'))
    (root/'request.json').write_bytes(wire(arm))
    transfer=m.j.curl_capture.capture(root,URL,root/'request.json',m.j.DEADLINES,m.j.MAX_RESPONSE,phase_timing=True)
    write_new(root/'transfer.json',transfer)
    result=replay(arm)
    write_new(root/'result.json',result)
    write_new(root/'diagnostic.json',m.diagnostic(root))
    return {k:v for k,v in result.items() if k not in ('answers','final_content')}


def main():
    os.umask(0o077)
    if sys.argv[1:]==['plan']:
        print(json.dumps(plan(),sort_keys=True,indent=2)); return
    if len(sys.argv)!=3 or sys.argv[2] not in ORDER:
        raise SystemExit('Usage: nim_pair.py plan | run ARM | verify ARM')
    arm=sys.argv[2]
    if sys.argv[1]=='verify':
        print(json.dumps(replay(arm),ensure_ascii=False,sort_keys=True,indent=2)); return
    if sys.argv[1]!='run':
        raise SystemExit('unknown action')
    if subprocess.check_output(['git','-C',str(HERE),'status','--porcelain'],text=True):
        raise ValueError('dirty checkout')
    if m.load(HERE/'plan.json')!=m.plan() or m.load(HERE/'nim-plan.json')!=plan():
        raise ValueError('frozen plan identity')
    source=subprocess.check_output(['git','-C',str(HERE),'rev-parse','HEAD'],text=True).strip()
    print(json.dumps(run(arm,source),sort_keys=True))


if __name__=='__main__':
    main()
