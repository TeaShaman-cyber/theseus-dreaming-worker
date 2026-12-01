import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from clef_sufficiency import verify


class ClefArchive(unittest.TestCase):
    def test_exact_frozen_receipt_and_independent_audit(self):
        archive=Path(__file__).resolve().parents[1]/"runs/20261201-clef-sufficiency"
        manifest=(archive/"SHA256SUMS").read_bytes()
        self.assertEqual(hashlib.sha256(manifest).hexdigest(),
                         "250cac34fa0a61c75fe7ac2aaa54ede78aff5a5836b92209a841abdf8cbf6eb7")
        names={"receipt.jsonl","summary.json","independent.py","audit.json","usage-after.json"}
        entries=manifest.decode().splitlines()
        self.assertEqual(len(entries),len(names))
        for name in names:
            digest=hashlib.sha256((archive/name).read_bytes()).hexdigest()
            self.assertIn(digest+"  "+name,entries)
        receipt=(archive/"receipt.jsonl").read_bytes()
        result=verify(receipt)
        self.assertEqual(result["status"],"COMPLETE")
        self.assertEqual(result["source_sha"],"5edecf20315ba31612f5cd2d85a42c3cab0e9c8c")
        self.assertEqual(result,json.loads((archive/"summary.json").read_bytes()))
        self.assertEqual(subprocess.check_output([sys.executable,"-B",str(archive/"independent.py")],input=receipt),
                         (archive/"audit.json").read_bytes())
