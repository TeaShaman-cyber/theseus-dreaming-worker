"""Verify the frozen B1 receipt, journal and independent audit."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from tdecision_pairs import verify

ARCHIVE=Path(__file__).resolve().parents[1]/"runs/20261203-tdecision-pairs"


class PairSelectionArchive(unittest.TestCase):
    def test_exact_archive_and_independent_audit(self):
        manifest=(ARCHIVE/"SHA256SUMS").read_bytes()
        self.assertEqual(hashlib.sha256(manifest).hexdigest(),
                         "0b0e2cb206531d37024f8e05c2f7c9bf26c54a4448f53197d5241986bec58149")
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
                         ("a39b42ff3cce684aed6471931d7bcaeb141070f9","46985234923","1"))
        result=verify(raw)
        self.assertEqual(result["status"],"COMPLETE")
        self.assertEqual(result,json.loads((ARCHIVE/"summary.json").read_bytes()))
        self.assertEqual(subprocess.check_output([sys.executable,"-B",str(ARCHIVE/"independent.py")]),
                         (ARCHIVE/"audit.json").read_bytes())

    def test_independent_cli_rejects_paths(self):
        result=subprocess.run([sys.executable,"-B",str(ARCHIVE/"independent.py"),"receipt.jsonl"],
                              capture_output=True,check=False)
        self.assertNotEqual(result.returncode,0)
        self.assertEqual(result.stdout,b"")
        self.assertIn(b"does not accept arguments",result.stderr)
