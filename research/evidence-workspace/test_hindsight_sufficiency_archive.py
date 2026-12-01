import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from hindsight_sufficiency import verify


class SufficiencyArchive(unittest.TestCase):
    def test_exact_frozen_receipt_and_independent_audit(self):
        archive=Path(__file__).resolve().parents[1]/"runs/20261201-hindsight-sufficiency"
        manifest=(archive/"SHA256SUMS").read_bytes()
        self.assertEqual(hashlib.sha256(manifest).hexdigest(),
                         "ee57a36ea64a8320fa1c94a20b07d3108415abcd8ef8d696e9cf8e8b7b84281f")
        names={"receipt.jsonl","summary.json","time.txt","model-files.sha256",
               "runtime.txt","cpu.txt","disk.txt","memory.txt","independent.py","audit.json"}
        entries=manifest.decode().splitlines()
        self.assertEqual(len(entries),len(names))
        for name in names:
            digest=hashlib.sha256((archive/name).read_bytes()).hexdigest()
            self.assertIn(digest+"  "+name,entries)
        receipt=(archive/"receipt.jsonl").read_bytes()
        result=verify(receipt)
        self.assertEqual(result["status"],"COMPLETE")
        self.assertEqual(result["source_sha"],"6aa12f4fd0ead28c099c2307afe69b23d5967872")
        self.assertEqual(result,json.loads((archive/"summary.json").read_bytes()))
        self.assertEqual(subprocess.check_output([sys.executable,"-B",str(archive/"independent.py")],input=receipt),
                         (archive/"audit.json").read_bytes())
