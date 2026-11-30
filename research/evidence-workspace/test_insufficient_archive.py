import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from insufficient import verify
from pilot import wire


class InsufficientArchive(unittest.TestCase):
    def test_exact_frozen_receipt_and_independent_audit(self):
        archive=Path(__file__).resolve().parents[1]/"runs/20261201-insufficient-evidence"
        manifest=(archive/"SHA256SUMS").read_bytes()
        self.assertEqual(hashlib.sha256(manifest).hexdigest(),
                         "8fecda49b4c8777b459509ceacd76a07213f98f36ea3950b9ec223b91dbd6c99")
        names={"deterministic.json","disk.txt","memory.txt","model-runtime.sha256",
               "receipt.jsonl","runtime.txt","server-tail.txt","simulated.json","summary.json","time.txt"}
        lines=manifest.decode().splitlines()
        self.assertEqual(len(lines),len(names))
        for name in names:
            digest=hashlib.sha256((archive/name).read_bytes()).hexdigest()
            self.assertIn(digest+"  "+name,lines)
        receipt=(archive/"receipt.jsonl").read_bytes()
        result=verify(receipt)
        self.assertEqual(result["status"],"COMPLETE")
        self.assertEqual(result["source_sha"],"0ebca75ca1e26a8c07af28f2beb029e7fdbc188a")
        self.assertEqual(wire(result),wire(json.loads((archive/"summary.json").read_bytes())))
        audit=(archive/"audit.json").read_bytes()
        self.assertEqual(hashlib.sha256(audit).hexdigest(),
                         "ac58c6511784a54c15cf4f415018dfc1917815cf307d822ca6435b3efb93cb91")
        self.assertEqual(subprocess.check_output([sys.executable,"-B",str(archive/"independent.py")],input=receipt),audit)
