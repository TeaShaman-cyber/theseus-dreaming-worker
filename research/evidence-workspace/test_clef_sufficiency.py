import copy
import unittest
from clef_sufficiency import CASES, MODELS, request, request_sha, evaluate, summarize
from hindsight_sufficiency import request as prior_request

def row(c,model):
    label=c["gold"]
    level="0" if label=="N" else "2"
    return dict(case=c["id"],model=model,request_sha=request_sha(c,model),latency_ns=10,
                response=dict(success=True,result=dict(model=model,answers={
                   "relation":dict(type="choice",choice=label,probabilities={k:float(k==label) for k in ("S","C","N")}),
                   "sufficient":dict(type="score",score=int(level),probabilities={k:float(k==level) for k in ("0","1","2")})},
                   usage=dict(input_tokens=100,output_tokens=0)),errors=[],messages=[]))

class ClefTest(unittest.TestCase):
    def test_exact_joint_request(self):
        for c in CASES:
            for model in MODELS:
                self.assertEqual(request(c,model),dict(prior_request(c,"joint"),model=model))
    def test_perfect_partial_and_invalid(self):
        rows=[row(c,m) for m in MODELS for c in CASES]
        s=summarize(rows)
        self.assertEqual(s["models"]["clef"]["correct_decisive"],24)
        self.assertEqual(s["models"]["clef-flash"]["neutral_deferred"],12)
        self.assertEqual(summarize(rows[:1])["models"]["clef-flash"]["observed"],1)
        for field,value in (("case","wrong"),("request_sha","0"*64),("latency_ns",-1)):
            bad=copy.deepcopy(rows[0]);bad[field]=value
            with self.assertRaises(ValueError):
                evaluate(CASES[0],MODELS[0],bad)
        bad=copy.deepcopy(rows[0])
        bad["response"]["result"]["answers"]["relation"]["probabilities"]["N"]=True
        with self.assertRaises(ValueError):
            evaluate(CASES[0],MODELS[0],bad)
        bad=copy.deepcopy(rows[0])
        bad["response"]["success"]=False
        with self.assertRaises(ValueError):
            evaluate(CASES[0],MODELS[0],bad)
    def test_ties_defer(self):
        r=row(CASES[0],MODELS[0])
        r["response"]["result"]["answers"]["relation"].update(choice="S",probabilities={"S":.5,"C":.5,"N":0.0})
        self.assertEqual(evaluate(CASES[0],MODELS[0],r)[0],None)

    def test_partial_cli_has_nonzero_status(self):
        import json
        import subprocess
        import sys
        import clef_sufficiency as cf
        from nli_encoder import wire
        h=dict(**cf.header(),source_sha="a"*40,before=dict(day="2026-12-01",neurons=0,calls=0))
        data=wire(h)+b"\n"+wire(row(CASES[0],MODELS[0]))+b"\n"
        p=subprocess.run([sys.executable,"-B",cf.__file__,"verify"],input=data,capture_output=True)
        self.assertEqual(json.loads(p.stdout)["status"],"PARTIAL")
        self.assertEqual(p.returncode,2)

    def test_raw_response_journal_precedes_decode(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch,MagicMock
        from clef_sufficiency import api
        response=MagicMock()
        response.status=200
        response.read.return_value=b'{malformed'
        with TemporaryDirectory() as d,patch("clef_sufficiency.build_opener") as opener:
            opener.return_value.open.return_value.__enter__.return_value=response
            path=Path(d)/"raw"
            with self.assertRaises(ValueError):
                api("/test",b"{}",response_path=path)
            self.assertEqual(path.read_bytes(),b'{malformed')
