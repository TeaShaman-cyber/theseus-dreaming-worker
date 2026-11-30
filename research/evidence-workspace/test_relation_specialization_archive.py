import hashlib
from pathlib import Path
import subprocess
import sys
import unittest

from relation_specialization import verify
from pilot import wire
import json


def check_archive(test,archive,verify,manifest_sha,source_sha,audit_sha):
    manifest=(archive/"SHA256SUMS").read_bytes()
    test.assertEqual(hashlib.sha256(manifest).hexdigest(),
                     manifest_sha)
    names={"deterministic.json","disk.txt","memory.txt","model-runtime.sha256",
           "receipt.jsonl","runtime.txt","server-tail.txt","simulated.json","summary.json","time.txt"}
    lines=manifest.decode().splitlines()
    test.assertEqual(len(lines),len(names))
    for name in names:
        digest=hashlib.sha256((archive/name).read_bytes()).hexdigest()
        test.assertIn(digest+"  "+name,lines)
    receipt=(archive/"receipt.jsonl").read_bytes()
    result=verify(receipt)
    test.assertEqual(result["status"],"COMPLETE")
    test.assertEqual(result["source_sha"],source_sha)
    test.assertEqual(wire(result),wire(json.loads((archive/"summary.json").read_bytes())))
    audit=(archive/"audit.json").read_bytes()
    test.assertEqual(hashlib.sha256(audit).hexdigest(),
                     audit_sha)
    test.assertEqual(subprocess.check_output([sys.executable,"-B",str(archive/"independent.py")],input=receipt),audit)

class RelationArchive(unittest.TestCase):
    def test_exact_frozen_receipt_and_independent_audit(self):
        check_archive(self,Path(__file__).resolve().parents[1]/"runs/20261201-relation-specialization",
                      verify,"7b827482588fd4f61f909bca6f921480dbbb48ea1c06ec50ab29bf8de3a3903e",
                      "686b64a7a69f844607b431bf1661c7a784185a78",
                      "f173cbed847b0be6ee37600629bfea5af00f450e09a8477842afbbea2a725eb4")
