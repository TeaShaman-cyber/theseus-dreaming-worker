"""Regression for the exact C model receipt and independent audit."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from tdecision_advisory import verify

ARCHIVE=Path(__file__).resolve().parents[1]/"runs/20261203-tdecision-advisory"


class AdvisoryArchiveTest(unittest.TestCase):
    def test_exact_archive(self):
        manifest=(ARCHIVE/"SHA256SUMS").read_bytes()
        self.assertEqual(hashlib.sha256(manifest).hexdigest(),
                         "a358731d59e6ae4b0c427fc5e0cd0f828e88959cf4acf479eabe3eef8308fc19")
        entries=[line.split("  ",1) for line in manifest.decode().splitlines()]
        self.assertEqual(len(entries),len({name for _,name in entries}))
        self.assertEqual({name for _,name in entries},
                         {f.name for f in ARCHIVE.iterdir() if f.is_file() and f.name not in ("README.md","SHA256SUMS")})
        for sha,name in entries:
            self.assertEqual(Path(name).name,name)
            self.assertEqual(hashlib.sha256((ARCHIVE/name).read_bytes()).hexdigest(),sha)
        raw=(ARCHIVE/"receipt.jsonl").read_bytes()
        head=json.loads(raw.splitlines()[0])
        self.assertEqual((head["source_sha"],head["run_id"],head["run_attempt"]),
                         ("cb6999dc65693c7bd96c970471391bcd9b9655d8","47038119425","1"))
        result=verify(raw)
        self.assertEqual(result["status"],"COMPLETE")
        self.assertEqual(result,json.loads((ARCHIVE/"summary.json").read_bytes()))
        self.assertEqual(subprocess.check_output([sys.executable,"-B",str(ARCHIVE/"independent.py")]),
                         (ARCHIVE/"audit.json").read_bytes())

    def test_no_external_paths(self):
        r=subprocess.run([sys.executable,"-B",str(ARCHIVE/"independent.py"),"receipt.jsonl"],
                         capture_output=True,check=False)
        self.assertNotEqual(r.returncode,0)
        self.assertEqual(r.stdout,b"")
        self.assertIn(b"does not accept arguments",r.stderr)
