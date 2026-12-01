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
                         "4d060bab743d78cbf8ec04cac30bbade5428fafb53cbfa673d03d60d097d983e")
        for line in manifest.decode().splitlines():
            expected,name=line.split("  ",1)
            self.assertEqual(hashlib.sha256((archive/name).read_bytes()).hexdigest(),expected)
        receipt=(archive/"receipt.jsonl").read_bytes()
        self.assertEqual(verify(receipt),json.loads((archive/"summary.json").read_bytes()))
        self.assertEqual(subprocess.check_output([sys.executable,"-B",str(archive/"independent.py")],input=receipt),
                         (archive/"audit.json").read_bytes())

    def test_independent_audit_agrees_on_tied_pairs(self):
        from test_bilingual_nli import receipt,rows
        archive=Path(__file__).resolve().parents[1]/"runs/20261201-bilingual-nli"
        rs=rows()
        for row in rs[:2]:
            row["logits"]=[1,1,1]
        data=receipt(rs)
        audit=json.loads(subprocess.check_output([sys.executable,"-B",str(archive/"independent.py")],input=data))
        self.assertEqual(audit["result"]["paired"],dict(observed=18,agree=17,both_correct=17,both_wrong_agree=0))

    def test_native_task_hash_normalizes_completed_checkboxes(self):
        # SpecD 0.2.0 hashes task structure independently of completion.
        # Native status on an exact archive copy confirms all artifacts complete.
        archive=Path(__file__).resolve().parents[2]/".specd/archive/20261201-024911-research-bilingual-nli"
        tasks=(archive/"tasks.md").read_bytes()
        manifest=json.loads((archive/"manifest.json").read_bytes())
        artifact=next(x for x in manifest["artifacts"] if x["type"]=="tasks")
        normalized=tasks.replace(b"[x]",b"[ ]")
        self.assertEqual("sha256:"+hashlib.sha256(normalized).hexdigest(),
                         artifact["files"][0]["validatedHash"])
