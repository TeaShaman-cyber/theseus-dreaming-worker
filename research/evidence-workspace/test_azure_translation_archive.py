import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from azure_translation import verify, verify_translation


class TranslationArchive(unittest.TestCase):
    def test_exact_frozen_receipt_and_independent_audit(self):
        archive=Path(__file__).resolve().parents[1]/"runs/20261201-azure-translation"
        manifest=(archive/"SHA256SUMS").read_bytes()
        self.assertEqual(hashlib.sha256(manifest).hexdigest(),
                         "59d05631d1effb9783fac9ff8fe41ff013cf85ebbb994e2a0a912c03ba7e4114")
        expected={"translation.json","receipt.jsonl","summary.json","independent.py","audit.json","usage-after.json"}
        entries=manifest.decode().splitlines()
        self.assertEqual(len(entries),len(expected))
        for name in expected:
            digest=hashlib.sha256((archive/name).read_bytes()).hexdigest()
            self.assertIn(digest+"  "+name,entries)
        t=verify_translation(json.loads((archive/"translation.json").read_bytes()))
        receipt=(archive/"receipt.jsonl").read_bytes()
        result=verify(receipt,t)
        self.assertEqual(result["status"],"COMPLETE")
        self.assertEqual(result["source_sha"],"f5eae0ae4d5c246609370824ec06633166749b8d")
        self.assertEqual(result,json.loads((archive/"summary.json").read_bytes()))
        self.assertEqual(subprocess.check_output([sys.executable,"-B",str(archive/"independent.py")],input=receipt),
                         (archive/"audit.json").read_bytes())
