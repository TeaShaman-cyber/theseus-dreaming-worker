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

    def test_replay_rejects_unfrozen_labels_and_invalid_fields(self):
        import copy
        sel=json.loads((ARCHIVE/"selection.json").read_bytes())
        translation=json.loads((ARCHIVE/"translation.json").read_bytes())
        clef=read_rows(ARCHIVE/"clef.jsonl")
        encoder=read_rows(ARCHIVE/"encoder.jsonl")
        bad=copy.deepcopy(sel)
        bad["cases"][0]["gold"]="N" if bad["cases"][0]["gold"]!="N" else "S"
        with self.assertRaises(ValueError):
            summary(bad,translation,clef,encoder)
        for field,value in (("tokens",0),("tokens",513),("tokens",True),("latency_ns",-1),("extra","echo")):
            with self.subTest(field=field,value=value),self.assertRaises(ValueError):
                summary(sel,translation,clef,[dict(encoder[0],**{field:value}),*encoder[1:]])
        for mutation in ("envelope","model","choice","usage","day","latency","extra"):
            bad=copy.deepcopy(clef[0])
            r=bad["response"]
            if mutation=="envelope":r["success"]=False
            if mutation=="model":r["result"]["model"]="wrong"
            if mutation=="choice":r["result"]["answers"]["relation"]["choice"]="wrong"
            if mutation=="usage":r["result"]["usage"]["input_tokens"]=-1
            if mutation=="day":bad["day"]="2026-12-02"
            if mutation=="latency":bad["latency_ns"]=-1
            if mutation=="extra":r["result"]["echo"]="unexpected text"
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):
                summary(sel,translation,[bad,*clef[1:]],encoder)

    def test_score_matches_rounded_probability_expectation(self):
        import copy
        sel=json.loads((ARCHIVE/"selection.json").read_bytes())
        translation=json.loads((ARCHIVE/"translation.json").read_bytes())
        clef=read_rows(ARCHIVE/"clef.jsonl")
        encoder=read_rows(ARCHIVE/"encoder.jsonl")
        bad=copy.deepcopy(clef[0])
        bad["response"]["result"]["answers"]["sufficient"]["score"]=0
        with self.assertRaisesRegex(ValueError,"score expected value"):
            summary(sel,translation,[bad,*clef[1:]],encoder)
