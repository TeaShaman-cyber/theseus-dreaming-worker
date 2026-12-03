"""Regression for the exact B2 model receipt and independent audit."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from tdecision_packets import verify

ARCHIVE=Path(__file__).resolve().parents[1]/"runs/20261203-tdecision-packets"


class PacketArchiveTest(unittest.TestCase):
    def test_exact_archive(self):
        manifest=(ARCHIVE/"SHA256SUMS").read_bytes()
        self.assertEqual(hashlib.sha256(manifest).hexdigest(),
                         "7733f09863016353533a873f1e48c40094c43f96dea7aa7ece638bdc702b0e75")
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
                         ("45350388828d436f7567445fabb57266c11510ed","47036004237","1"))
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
