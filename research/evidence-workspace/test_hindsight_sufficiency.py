import copy
import unittest

from hindsight_sufficiency import CASES, LEVELS, header, roster, request, request_sha, summarize, verify, wire


def perfect_rows():
    rows=[]
    for c,arm in roster():
        answers={}
        if arm!="sufficiency":
            answers["relation"]=dict(type="choice",choice=c["gold"],confidence=1.0,
                            probabilities={k:float(k==c["gold"]) for k in ("S","C","N")})
        if arm!="relation":
            level=0 if c["gold"]=="N" else 2
            answers["sufficient"]=dict(type="score",score=float(level),confidence=1.0,
                    legend=dict(zip(("0","1","2"),LEVELS)),
                    probabilities={str(k):float(k==level) for k in range(3)})
        rows.append(dict(case=c["id"],arm=arm,request_sha=request_sha(c,arm),latency_ns=10,
            response=dict(model="hs-decide-1-flash",answers=answers,usage=dict(input_tokens=100,output_tokens=0))))
    return rows


def receipt(rows):
    h=dict(**header(),source_sha="a"*40,run_id="12",run_attempt="1",init_ns=1)
    return b"\n".join(wire(r) for r in [h,*rows,dict(kind="summary",result=summarize(rows))])+b"\n"


class SufficiencyTest(unittest.TestCase):
    def test_matched_questions(self):
        self.assertEqual(len(roster()),108)
        for c in CASES:
            a,b,j=(request(c,k) for k in ("relation","sufficiency","joint"))
            self.assertEqual(a["state"],b["state"])
            self.assertEqual(a["state"],j["state"])
            self.assertEqual(j["questions"],dict(a["questions"],**b["questions"]))
            self.assertEqual(set(j["questions"]),{"relation","sufficient"})

    def test_complete_and_partial(self):
        rows=perfect_rows()
        self.assertEqual(verify(receipt(rows))["status"],"COMPLETE")
        self.assertEqual(verify(receipt(rows[:2]))["status"],"PARTIAL")
        result=summarize(rows)
        self.assertEqual(result["joint"]["correct_decisive"],24)
        self.assertEqual(result["joint"]["neutral_deferred"],12)
        self.assertEqual(result["separate"]["false_decisive"],0)
        self.assertEqual(result["matched"]["relation_equal"],36)
        self.assertEqual(result["matched"]["sufficiency_equal"],36)

    def test_missing_and_invalid_score_rejected(self):
        rows=perfect_rows()
        i=next(i for i,r in enumerate(rows) if r["arm"]=="joint")
        for field,value in (("score",False),("confidence",2),("probabilities",{"0":0.0,"1":0.0,"2":0.5})):
            bad=copy.deepcopy(rows)
            bad[i]["response"]["answers"]["sufficient"][field]=value
            with self.assertRaises(ValueError):
                summarize(bad)

    def test_conflict_and_partial_defer(self):
        rows=perfect_rows()
        r=next(r for r in rows if r["arm"]=="joint" and r["case"]=="time/S/en")
        a=r["response"]["answers"]["sufficient"]
        a.update(score=1.0,confidence=1.0,probabilities={"0":0.0,"1":1.0,"2":0.0})
        result=summarize(rows)
        self.assertEqual(result["joint"]["correct_decisive"],23)
        self.assertEqual(result["joint"]["decisive_deferred"],1)
        self.assertEqual(result["joint"]["relation_correct"],36)
        self.assertEqual(result["matched"]["sufficiency_equal"],35)

    def test_strict_shared_receipt_contract(self):
        import json
        import subprocess
        import sys
        import hindsight_sufficiency as hs
        data=receipt(perfect_rows())
        records=[json.loads(line) for line in data.splitlines()]
        records[-1]["result"]["joint"]["false_decisive"]=False
        with self.assertRaises(ValueError):
            hs.verify(b"\n".join(wire(r) for r in records))
        p=subprocess.run([sys.executable,"-B",hs.__file__,"verify"],
                         input=receipt(perfect_rows()[:1]),capture_output=True)
        self.assertEqual(json.loads(p.stdout)["status"],"PARTIAL")
        self.assertEqual(p.returncode,2)
