"""Independently pinned original hosted evidence and exact offline replay."""
import hashlib
from pathlib import Path
import subprocess
import sys
import unittest
from pilot import verify_receipt
from workspace import report, wire
from pilot import simulate
import json

ROOT=Path(__file__).resolve().parents[2]
ARCHIVE=ROOT/"research/runs/20261130-duckdb-evidence-workspace"

class ArchivedWorkspace(unittest.TestCase):
    def test_exact_original_manifest_and_replay(self):
        manifest=(ARCHIVE/"SHA256SUMS").read_bytes()
        self.assertEqual(hashlib.sha256(manifest).hexdigest(),
                         "a11e0df1eb256341159b75695880b22f1bda6a760fed3802c2c4f0fffc287c8a")
        files={"deterministic.json","disk.txt","memory.txt","model-runtime.sha256",
               "receipt.jsonl","runtime.txt","server-tail.txt","simulated.json","summary.json","time.txt"}
        expected={}
        for line in manifest.decode().splitlines():
            digest,name=line.split("  ",1)
            self.assertNotIn(name,expected)
            expected[name]=digest
        self.assertEqual(set(expected),files)
        for name,digest in expected.items():
            self.assertEqual(hashlib.sha256((ARCHIVE/name).read_bytes()).hexdigest(),digest)
        self.assertEqual(wire(report()),wire(json.loads((ARCHIVE/"deterministic.json").read_bytes())))
        self.assertEqual(wire(simulate()),wire(json.loads((ARCHIVE/"simulated.json").read_bytes())))
        result=verify_receipt((ARCHIVE/"receipt.jsonl").read_bytes())
        self.assertEqual(result["status"],"COMPLETE")
        self.assertEqual(wire(result),wire(json.loads((ARCHIVE/"summary.json").read_bytes())))
        self.assertEqual(result["result"]["complete_cells"],18)
        for arm,correct,unsupported,tokens in (("full",2,0,5805),("scoped",2,1,2649),("adaptive",2,3,2465)):
            a=result["result"]["arms"][arm]
            self.assertEqual((a["guarded_correct"],a["unsupported_allow"],a["total_tokens"],a["lookups"]),(correct,unsupported,tokens,0))
