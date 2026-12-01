import copy
import unittest

from nli_encoder import CASES, LABELS, classify, overlay, score, validate_rows, pair_digest


class EncoderTest(unittest.TestCase):
    def test_exact_label_mapping_and_ties(self):
        self.assertEqual(LABELS, ("C", "S", "N"))
        self.assertEqual([classify(v) for v in ([3,1,2],[1,3,2],[1,2,3])],list(LABELS))
        self.assertIsNone(classify([1,1,0]))
        for v in ([1,2], [1,2,float("nan")], [True,2,3], [1,2,float("inf")]):
            with self.assertRaises(ValueError):
                classify(v)

    def test_gate_is_separate_from_textual_judgment(self):
        blocked=[c for c in CASES if not c["eligible"]]
        self.assertEqual(len(CASES),54)
        self.assertEqual(len(blocked),4)
        for c in blocked:
            self.assertEqual(overlay(c,"C"),"N")
        for c in CASES:
            if c["eligible"]:
                self.assertEqual(overlay(c,"C"),"C")

    def test_receipt_identity_and_prefix(self):
        rows=[dict(case=c["id"],pair_sha=pair_digest(c),
                   logits=[3.0 if c["gold"]==l else 0.0 for l in LABELS],
                   ids=[1,10,2,20,2],mask=[1]*5,types=[0,0,0,1,1],
                   latency_ns=100) for c in CASES]
        self.assertTrue(validate_rows(rows))
        self.assertFalse(validate_rows(rows[:2]))
        result=score(rows)
        self.assertEqual(result["all"]["raw"]["correct"],54)
        self.assertEqual(result["snli"]["raw"]["correct"],30)
        for field,value in (("pair_sha","0"*64),("case","wrong"),("ids",[1,2]),("mask",[0]*5),("types",[0]*5),("latency_ns",-1)):
            bad=copy.deepcopy(rows)
            bad[0][field]=value
            with self.assertRaises(ValueError):
                validate_rows(bad)
        with self.assertRaises(ValueError):
            validate_rows(rows+[rows[-1]])

    def test_receipt_rejects_duplicate_keys_and_fixture_drift(self):
        from unittest.mock import patch
        import nli_encoder as enc
        h=dict(**enc.header(),source_sha="a"*40,init_ns=1,peak_rss_kib=1)
        data=enc.wire(h)+b"\n"
        self.assertEqual(enc.verify(data)["status"],"PARTIAL")
        with self.assertRaises(ValueError):
            enc.verify(b'{"kind":"header",'+data[1:])
        changed=copy.deepcopy(CASES)
        changed[0]["premise"]+=" changed"
        with patch.object(enc,"CASES",changed):
            with self.assertRaises(ValueError):
                enc.verify(data)

    def test_numeric_pins_are_type_strict(self):
        import nli_encoder as enc
        h=dict(**enc.header(),source_sha="a"*40,init_ns=1,peak_rss_kib=1)
        for key in ("threads","max_length","max_calls"):
            with self.assertRaises(ValueError):
                enc.verify(enc.wire(dict(h,**{key:float(h[key])}))+b"\n")

    def test_scratch_boundary(self):
        import os
        import tempfile
        from pathlib import Path
        from nli_encoder import scratch
        old=Path.cwd()
        with tempfile.TemporaryDirectory(prefix=".dw166-",dir=Path.home()) as name:
            try:
                os.chdir(name)
                Path("model").mkdir()
                self.assertEqual(scratch(),Path(name))
                Path("model/config.json").symlink_to("/etc/hosts")
                with self.assertRaises(ValueError):
                    scratch()
            finally:
                os.chdir(old)
        with self.assertRaises(ValueError):
            scratch()

    def test_public_temp_directory_not_accepted(self):
        import os
        import tempfile
        from pathlib import Path
        from nli_encoder import scratch
        old=Path.cwd()
        with tempfile.TemporaryDirectory(prefix="dw166-",dir="/tmp") as name:
            try:
                os.chdir(name)
                Path("model").mkdir()
                with self.assertRaises(ValueError):
                    scratch()
            finally:
                os.chdir(old)

    def test_terminal_summary_types_are_strict(self):
        import json
        from pathlib import Path
        import nli_encoder as enc
        archive=Path(__file__).resolve().parents[1]/"runs/20261201-nli-encoder/receipt.jsonl"
        rows=[json.loads(line) for line in archive.read_bytes().splitlines()]
        self.assertEqual(enc.verify(archive.read_bytes())["status"],"COMPLETE")
        rows[-1]["result"]["all"]["raw"]["unresolved"]=False
        with self.assertRaises(ValueError):
            enc.verify(b"\n".join(enc.wire(r) for r in rows))

    def test_partial_cli_has_nonzero_status(self):
        import json
        import subprocess
        import sys
        import nli_encoder as enc
        h=dict(**enc.header(),source_sha="a"*40,init_ns=1,peak_rss_kib=1)
        p=subprocess.run([sys.executable,"-B",enc.__file__,"verify"],
                         input=enc.wire(h)+b"\n",capture_output=True)
        self.assertEqual(json.loads(p.stdout)["status"],"PARTIAL")
        self.assertEqual(p.returncode,2)
