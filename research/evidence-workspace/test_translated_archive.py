import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from translated_local import encoder_verify, hs_verify


class TranslatedArchive(unittest.TestCase):
    def test_exact_frozen_receipts_and_independent_audit(self):
        archive=Path(__file__).resolve().parents[1]/"runs/20261201-translated-local"
        manifest=(archive/"SHA256SUMS").read_bytes()
        self.assertEqual(hashlib.sha256(manifest).hexdigest(),
                         "86c49945b13129de76f4faa19ab19d933ecd8743cbda7abc6f99a787f844cbcd")
        entries=manifest.decode().splitlines()
        self.assertEqual(len(entries),18)
        for line in entries:
            expected,name=line.split("  ",1)
            self.assertEqual(hashlib.sha256((archive/name).read_bytes()).hexdigest(),expected)
        for prefix,verify in (("encoder",encoder_verify),("hindsight",hs_verify)):
            actual=verify((archive/(prefix+"-receipt.jsonl")).read_bytes())
            self.assertEqual(actual["status"],"COMPLETE")
            self.assertEqual(actual,json.loads((archive/(prefix+"-summary.json")).read_bytes()))
        self.assertEqual(subprocess.check_output([sys.executable,"-B",str(archive/"independent.py")]),
                         (archive/"audit.json").read_bytes())
