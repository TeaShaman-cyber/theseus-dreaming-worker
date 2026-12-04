"""One fixed, separately admitted pair; never rerun an existing attempt."""
import json
import os
from pathlib import Path
import subprocess
import sys

import matched as m

HERE=Path(__file__).resolve().parent
ROOT=Path.home()/'.dw190-matched-phase-qualified-02-20261204'
ORDER=('compact','expanded')
ATTEMPT='phase-qualified-02'


def write_new(path,row):
    with path.open('x') as out:
        json.dump(row,out,sort_keys=True,indent=2)
        out.write('\n')


def plan():
    return dict(attempt=ATTEMPT,order=list(ORDER),max_calls=2,retry=False,
                original_plan_sha=m.j.sha((HERE/'plan.json').read_bytes()))


def execute(source):
    ROOT.mkdir(mode=0o700)
    m.j.private_root(ROOT)
    write_new(ROOT/'pair-start.json',dict(plan=plan(),source_sha=source))
    arms={arm:'NOT_STARTED' for arm in ORDER}
    reason=None
    for index,arm in enumerate(ORDER):
        try:
            guard=m.j.preflight()
            remaining=guard['quota']['remaining']
            if type(remaining) is not int or remaining<len(ORDER)-index:
                raise ValueError('pair quota guard')
        except (ValueError,KeyError,TypeError,OSError,subprocess.SubprocessError) as exc:
            reason='ADMISSION_'+type(exc).__name__
            break
        arms[arm]='ATTEMPT_ENTERED'
        try:
            result=m.capture_arm(arm,ROOT/arm,guard,source)
            arms[arm]=result['outcome']
        except (ValueError,KeyError,TypeError,OSError,subprocess.SubprocessError) as exc:
            arms[arm]='ATTEMPT_OUTCOME_UNKNOWN'
            reason='CAPTURE_'+type(exc).__name__
            break
        if arms[arm]!='COMPLETE':
            reason='ARM_NOT_COMPLETE'
            break
    row=dict(attempt=ATTEMPT,source_sha=source,arms=arms,reason=reason,
             status='COMPLETE' if all(v=='COMPLETE' for v in arms.values()) else 'INCOMPLETE')
    write_new(ROOT/'pair-result.json',row)
    return row


def main():
    os.umask(0o077)
    if sys.argv[1:]==['plan']:
        print(json.dumps(plan(),sort_keys=True,indent=2))
        return
    if sys.argv[1:]!=['run']:
        raise SystemExit('Usage: matched_pair.py plan | run')
    if subprocess.check_output(['git','-C',str(HERE),'status','--porcelain'],text=True):
        raise ValueError('dirty checkout')
    if m.load(HERE/'plan.json')!=m.plan() or m.load(HERE/'pair-plan.json')!=plan():
        raise ValueError('frozen pair identity')
    source=subprocess.check_output(['git','-C',str(HERE),'rev-parse','HEAD'],text=True).strip()
    print(json.dumps(execute(source),sort_keys=True))


if __name__=='__main__':
    main()
