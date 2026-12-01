import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from hindsight_decision_probe import verify


class HindsightArchive(unittest.TestCase):
    def test_exact_frozen_receipt_and_independent_audit(self):
        archive=Path(__file__).resolve().parents[1]/"runs/20261201-hindsight-decision"
        manifest=(archive/"SHA256SUMS").read_bytes()
        self.assertEqual(hashlib.sha256(manifest).hexdigest(),
                         "e38eac665fd74db8efd8a3651f3a5ad3b3ad5008ff75aa01d25ddb7cbccd5bbd")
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
        self.assertEqual(result["source_sha"],"8022b71d64a346a4ca5f7e4957796d9434e444bf")
        self.assertEqual(result,json.loads((archive/"summary.json").read_bytes()))
        self.assertEqual(subprocess.check_output([sys.executable,"-B",str(archive/"independent.py")],input=receipt),
                         (archive/"audit.json").read_bytes())

    def test_independent_audit_excludes_unresolved_pairs(self):
        from test_hindsight_decision_probe import receipt,perfect_rows
        archive=Path(__file__).resolve().parents[1]/"runs/20261201-hindsight-decision"
        rows=perfect_rows()
        for row in rows[:2]:
            row["response"]["answers"]["relation"].update(
                choice="S",confidence=0.25,probabilities={"S":0.5,"C":0.5,"N":0.0})
        data=receipt(rows)
        audit=json.loads(subprocess.check_output([sys.executable,"-B",str(archive/"independent.py")],input=data))
        self.assertEqual(audit["result"]["paired"],dict(observed=18,agree=17,both_correct=17,both_wrong_agree=0))
