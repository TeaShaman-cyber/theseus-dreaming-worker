"""Archived independent judgments; quote custody does not prove support."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

import fresh_public_refresh as fresh


class BlindAdjudicationTest(unittest.TestCase):
    def test_archive_and_comparison_replay(self):
        p=fresh.ARCHIVE.parent/"20261204-refresh-blind-adjudication"
        manifest=(p/"SHA256SUMS").read_bytes()
        self.assertEqual(fresh.digest(manifest),"57f71af2c0984858a9b32fa15feed166cb826322a4b5bb05d05965a84d325bbb")
        for line in manifest.decode().splitlines():
            expected,name=line.split("  ",1)
            self.assertEqual(fresh.digest((p/name).read_bytes()),expected)
        result=subprocess.check_output([sys.executable,"-B",str(p/"compare.py")])
        self.assertEqual(result,(p/"comparison.json").read_bytes())
        d=json.loads(result)
        self.assertEqual(len(d["rows"]),20)
        self.assertEqual(len(d["disagreements"]),4)
        self.assertEqual(d["counts"]["full"]["both_with_format"],6)

    def test_judge_rejects_missing_duplicate_and_fabricated_witness(self):
        p=fresh.ARCHIVE.parent/"20261204-refresh-blind-adjudication"
        script="""
import copy,json,judge
from pathlib import Path
d=json.loads(Path('blind-result.json').read_bytes())
original={'judgments':d['judgments']}
assert judge.parse(json.dumps(original))==original
for mutation in ('missing','duplicate','fabricated','wrong_type'):
    bad=copy.deepcopy(original)
    rows=bad['judgments']
    if mutation=='missing':
        rows.pop()
    elif mutation=='duplicate':
        rows[-1]=rows[0]
    elif mutation=='fabricated':
        rows[0]['witness']='ABSENT WITNESS 0000000000000000000000'
    else:
        rows[0]['supported']=1
    try:
        judge.parse(json.dumps(bad))
    except ValueError:
        pass
    else:
        raise AssertionError(mutation)
"""
        subprocess.check_call([sys.executable,"-B","-c",script],cwd=p)

    def test_cli_rejects_caller_selected_paths(self):
        p=fresh.ARCHIVE.parent/"20261204-refresh-blind-adjudication"
        result=subprocess.run([sys.executable,"-B",str(p/"judge.py"),"verify",
                               str(p)],capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0)
        self.assertIn("usage:",result.stderr.lower())

    def test_capture_requires_private_regular_files(self):
        p=fresh.ARCHIVE.parent/"20261204-refresh-blind-adjudication"
        script="""
import tempfile,os
from pathlib import Path
import judge
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'capture'
    p.write_bytes(b'valid')
    p.chmod(0o600)
    assert judge.private_read(p,16)==b'valid'
    p.chmod(0o644)
    try:
        judge.private_read(p,16)
    except ValueError:
        pass
    else:
        raise AssertionError('public capture accepted')
    p.chmod(0o600)
    q=Path(d)/'link'
    q.symlink_to(p)
    try:
        judge.private_read(q,16)
    except (ValueError,OSError):
        pass
    else:
        raise AssertionError('symlink accepted')
    try:
        judge.private_read(p,2)
    except ValueError:
        pass
    else:
        raise AssertionError('oversize capture accepted')
"""
        subprocess.check_call([sys.executable,"-B","-c",script],cwd=p)

    def test_incomplete_capture_is_not_a_judgment(self):
        p=fresh.ARCHIVE.parent/"20261204-refresh-blind-adjudication"
        script="""
import judge
meta=dict(http=200,exit=0,reason=None)
for raw in (b'data: {broken json}\\n\\n', b'data: {"choices":[]}\\n\\n'):
    r=judge.project_capture(judge.wire(),raw,meta)
    assert r['outcome']!='COMPLETE'
    assert 'judgments' not in r
    assert r['raw_sha']==judge.sha(raw)
"""
        subprocess.check_call([sys.executable,"-B","-c",script],cwd=p)

    def test_prospective_repeat_comparison(self):
        p=fresh.ARCHIVE.parent/"20261204-refresh-blind-adjudication/qualified-repeat"
        result=subprocess.check_output([sys.executable,"-B",str(p/"compare_repeat.py")])
        self.assertEqual(result,(p/"comparison.json").read_bytes())
        d=json.loads(result)
        self.assertEqual(d["overall_agreement"],20)
        self.assertEqual(d["counts"]["baseline"]["repeat"],4)
        self.assertEqual(d["counts"]["full"]["repeat"],10)
        self.assertEqual(d["scope_error_reproduced"],2)
        self.assertEqual(len(d["changed_dimensions"]),3)
