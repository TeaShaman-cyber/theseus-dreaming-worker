"""Verify text-free external results and independent scoring."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from xnli_transfer import ARCHIVE, summary, read_rows


class XnliArchive(unittest.TestCase):
    def test_exact_frozen_receipts(self):
        manifest=(ARCHIVE/"SHA256SUMS").read_bytes()
        self.assertEqual(hashlib.sha256(manifest).hexdigest(),
                         "3fcb5031c2d2e272797d20237e5e697f5dc62f09b66d76fb030ed6adea0d262e")
        entries=manifest.decode().splitlines()
        self.assertEqual(len(entries),8)
        for line in entries:
            expected,name=line.split("  ",1)
            self.assertEqual(hashlib.sha256((ARCHIVE/name).read_bytes()).hexdigest(),expected)
        sel=json.loads((ARCHIVE/"selection.json").read_bytes())
        translation=json.loads((ARCHIVE/"translation.json").read_bytes())
        clef=read_rows(ARCHIVE/"clef.jsonl")
        encoder=read_rows(ARCHIVE/"encoder.jsonl")
        self.assertEqual(len(clef),180)
        self.assertEqual(len(encoder),90)
        result=summary(sel,translation,clef,encoder)
        self.assertEqual(result["status"],"COMPLETE")
        self.assertEqual(result,json.loads((ARCHIVE/"summary.json").read_bytes()))
        self.assertEqual(summary(sel,translation,clef[:-1],encoder)["status"],"PARTIAL")
        with self.assertRaises(ValueError):
            summary(sel,translation,[dict(clef[0],request_sha="0"*64),*clef[1:]],encoder)
        with self.assertRaises(ValueError):
            summary(sel,translation,clef,[dict(encoder[0],pair_sha="0"*64),*encoder[1:]])
        self.assertEqual(subprocess.check_output([sys.executable,"-B",str(ARCHIVE/"independent.py")]),
                         (ARCHIVE/"audit.json").read_bytes())

    def test_receipt_source_cannot_be_substituted(self):
        sel=json.loads((ARCHIVE/"selection.json").read_bytes())
        translation=json.loads((ARCHIVE/"translation.json").read_bytes())
        clef=read_rows(ARCHIVE/"clef.jsonl")
        encoder=read_rows(ARCHIVE/"encoder.jsonl")
        with self.assertRaises(ValueError):
            summary(sel,translation,[dict(clef[0],source_sha="a"*40),*clef[1:]],encoder)
        with self.assertRaises(ValueError):
            summary(sel,translation,clef,[dict(encoder[0],source_sha="a"*40),*encoder[1:]])
