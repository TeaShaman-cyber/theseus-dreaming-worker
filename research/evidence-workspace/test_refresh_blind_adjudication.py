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
        self.assertEqual(fresh.digest(manifest),"acf55f72fc29e62f0284da1fa8430958d729eda5c2c3040f574ce13160f63208")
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
