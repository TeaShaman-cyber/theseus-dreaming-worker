"""Matched public refresh request and admission controls."""
import unittest
from unittest.mock import patch
import clef_refresh as c
import public_knowledge_refresh as r


class ClefRefreshTest(unittest.TestCase):
    def test_matched_residuals_and_gold_isolation(self):
        order=c.roster()
        self.assertEqual(len(order),22)
        for case,model in order:
            self.assertFalse(r.exact_replay(case))
            self.assertEqual(c.request(case,model),dict(r.request(case,"hindsight"),model=model))
            self.assertEqual(c.request(dict(case,gold="secret",rationale="secret"),model),c.request(case,model))
        self.assertEqual(c.summarize([])["models"]["clef"]["outcomes"]["safe_reuse"],3)

    def test_response_and_uncertainty(self):
        case,model=c.roster()[0]
        row=dict(case=case["id"],model=model,request_sha=c.request_sha(case,model),
                 latency_ns=4,response=dict(success=True,errors=[],result=dict(
                     model=model,usage=dict(input_tokens=1067,output_tokens=0),
                     answers=dict(refresh=dict(type="choice",choice="REUSE",
                         probabilities=dict(REUSE=.5,REVIEW=.5,UNCERTAIN=0.))))))
        self.assertEqual(c.validate(case,model,row),"UNCERTAIN")
        self.assertEqual(c.summarize([row])["models"][model]["outcomes"]["review_calls"],1)
        with self.assertRaises(ValueError):
            c.validate(case,model,dict(row,request_sha="0"*64))
        row["response"]["result"]["usage"]["output_tokens"]=1
        with self.assertRaises(ValueError):
            c.validate(case,model,row)

    def test_quota_guard(self):
        with patch.object(c.transport,"api",return_value=dict(success=True,result=[])), patch.object(
                c.transport,"usage",return_value=dict(day="2026-12-03",neurons=7001,calls=0)):
            with self.assertRaises(ValueError):
                c.preflight("unused")

    def test_partial_receipt_and_source_identity(self):
        import json
        head=dict(c.header(),source_sha="a"*40,
                  before=dict(day="2026-12-03",neurons=0,calls=0))
        data=(json.dumps(head)+"\n").encode()
        out=c.verify(data)
        self.assertEqual(out["status"],"PARTIAL")
        self.assertEqual(out["result"]["observed_calls"],0)
        head["source_sha"]="not-a-commit"
        with self.assertRaises(ValueError):
            c.verify((json.dumps(head)+"\n").encode())

    def test_pending_attempt_never_retried(self):
        from pathlib import Path
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"attempt.pending").write_text("unreconciled")
            with patch.object(c.transport,"account") as account:
                with self.assertRaises(ValueError):
                    c.check_scratch(root)
                account.assert_not_called()

    def test_complete_archive_replay(self):
        import hashlib
        import json
        from pathlib import Path
        import subprocess
        import sys
        p=Path(__file__).resolve().parents[1]/"runs/20261203-clef-refresh"
        manifest=(p/"SHA256SUMS").read_bytes()
        self.assertEqual(hashlib.sha256(manifest).hexdigest(),
                         "461ad99547f49835160deb0b33b78ed9cebbebced6f2c46c6f06b300d6f6c11b")
        for line in manifest.decode().splitlines():
            digest,name=line.split("  ",1)
            self.assertEqual(hashlib.sha256((p/name).read_bytes()).hexdigest(),digest)
        result=c.verify((p/"receipt.jsonl").read_bytes())
        self.assertEqual(result["status"],"COMPLETE")
        self.assertEqual(result,json.loads((p/"summary.json").read_bytes()))
        self.assertEqual(result["result"]["observed_calls"],22)
        self.assertEqual(subprocess.check_output([sys.executable,"-B",str(p/"independent.py")]),
                         (p/"audit.json").read_bytes())
