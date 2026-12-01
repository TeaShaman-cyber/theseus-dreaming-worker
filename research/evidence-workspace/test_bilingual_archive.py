import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from bilingual_nli import verify


class BilingualArchive(unittest.TestCase):
    def test_exact_frozen_receipt_and_independent_audit(self):
        archive=Path(__file__).resolve().parents[1]/"runs/20261201-bilingual-nli"
        manifest=(archive/"SHA256SUMS").read_bytes()
        self.assertEqual(hashlib.sha256(manifest).hexdigest(),
                         "aebb742ab2ea2f329430299ae554edd7054b0b4550d9c281f2b4d9196dcc41b0")
        for line in manifest.decode().splitlines():
            expected,name=line.split("  ",1)
            self.assertEqual(hashlib.sha256((archive/name).read_bytes()).hexdigest(),expected)
        receipt=(archive/"receipt.jsonl").read_bytes()
        self.assertEqual(verify(receipt),json.loads((archive/"summary.json").read_bytes()))
        self.assertEqual(subprocess.check_output([sys.executable,"-B",str(archive/"independent.py")],input=receipt),
                         (archive/"audit.json").read_bytes())
