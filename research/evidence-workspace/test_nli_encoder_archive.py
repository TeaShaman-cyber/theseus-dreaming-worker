import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from nli_encoder import verify


class EncoderArchive(unittest.TestCase):
    def test_exact_frozen_receipt_and_independent_audit(self):
        archive=Path(__file__).resolve().parents[1]/"runs/20261201-nli-encoder"
        manifest=(archive/"SHA256SUMS").read_bytes()
        self.assertEqual(hashlib.sha256(manifest).hexdigest(),
                         "506ee362b9c5787eabed3e802ac122064203408779e17bc9cd77b27e8288aecd")
        for line in manifest.decode().splitlines():
            expected,name=line.split("  ",1)
            self.assertEqual(hashlib.sha256((archive/name).read_bytes()).hexdigest(),expected)
        receipt=(archive/"receipt.jsonl").read_bytes()
        result=verify(receipt)
        self.assertEqual(result["status"],"COMPLETE")
        self.assertEqual(result["source_sha"],"0f6d86c417855e784d6bf7e9b2ad5c56c218ea58")
        self.assertEqual(result,json.loads((archive/"summary.json").read_bytes()))
        self.assertEqual(subprocess.check_output([sys.executable,"-B",str(archive/"independent.py")],input=receipt),
                         (archive/"audit.json").read_bytes())
