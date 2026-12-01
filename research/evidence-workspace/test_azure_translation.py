import copy
import unittest

from azure_translation import (RUSSIAN, ARMS, source_texts, translations, roster,
    summarize, translation_receipt, verify_translation)
from clef_sufficiency import request_sha
from nli_encoder import wire


def fake_translation():
    return translation_receipt(
        [{"translations":[{"text":f"English {i}","to":"en"}]}
         for i in range(len(source_texts()))],"a"*40,100)


def fake_rows(receipt):
    rows=[]
    for c,m,a in roster(receipt):
        label=c["gold"]
        level="0" if label=="N" else "2"
        rows.append(dict(case=c["id"],model=m,arm=a,request_sha=request_sha(c,m),latency_ns=10,
            response=dict(success=True,result=dict(model=m,answers={
                "relation":dict(type="choice",choice=label,probabilities={k:float(k==label) for k in ("S","C","N")}),
                "sufficient":dict(type="score",score=int(level),probabilities={k:float(k==level) for k in ("0","1","2")})},
                usage=dict(input_tokens=100,output_tokens=0)),errors=[],messages=[])))
    return rows


class AzureTranslationTest(unittest.TestCase):
    def test_exact_mapping_and_matched_inputs(self):
        r=fake_translation()
        self.assertEqual(len(source_texts()),24)
        self.assertEqual(len(RUSSIAN),18)
        self.assertEqual(len(translations(r)),24)
        order=roster(r)
        self.assertEqual(len(order),108)
        for i in range(0,len(order),3):
            block=order[i:i+3]
            self.assertEqual(set(a for c,m,a in block),set(ARMS))
            self.assertEqual(len({(c["id"],c["gold"],m) for c,m,a in block}),1)
            translated=next(c for c,m,a in block if a=="azure")
            self.assertTrue(translated["premise"].startswith("English "))
        for mutate in ("missing","wrong_language","empty","wrong_source"):
            bad=copy.deepcopy(r)
            if mutate=="missing":bad["response"].pop()
            if mutate=="wrong_language":bad["response"][0]["translations"][0]["to"]="ru"
            if mutate=="empty":bad["response"][0]["translations"][0]["text"]=""
            if mutate=="wrong_source":bad["texts"][0]="other"
            with self.assertRaises(ValueError):verify_translation(bad)

    def test_perfect_partial_and_matched_transition(self):
        r=fake_translation()
        rows=fake_rows(r)
        s=summarize(rows,r)
        self.assertEqual(s["models"]["clef-flash"]["azure"]["correct_decisive"],12)
        self.assertEqual(s["models"]["clef"]["azure"]["neutral_deferred"],6)
        self.assertEqual(s["matched"]["clef"]["ru_to_azure"]["both_correct"],18)
        self.assertEqual(summarize(rows[:1],r)["models"]["clef-flash"]["ru"]["observed"],1)
        row=next(x for x in rows if x["arm"]=="azure" and x["case"]=="time/N/ru" and x["model"]=="clef-flash")
        row["response"]["result"]["answers"]["relation"].update(choice="S",probabilities={"S":1.0,"C":0.0,"N":0.0})
        row["response"]["result"]["answers"]["sufficient"].update(score=2,probabilities={"0":0.0,"1":0.0,"2":1.0})
        s=summarize(rows,r)
        self.assertEqual(s["matched"]["clef-flash"]["ru_to_azure"]["regressed"],1)
        self.assertEqual(s["models"]["clef-flash"]["azure"]["false_decisive"],1)
        row["request_sha"]="0"*64
        with self.assertRaises(ValueError):summarize(rows,r)

    def test_partial_cli_has_nonzero_status(self):
        import json
        import subprocess
        import sys
        import azure_translation as az
        r=az.verify_translation(json.loads((az.ARCHIVE/"translation.json").read_bytes()))
        h=dict(**az.header(r),source_sha="a"*40,before=dict(day="2026-12-01",neurons=0,calls=0))
        p=subprocess.run([sys.executable,"-B",az.__file__,"verify"],
                         input=wire(h)+b"\n",capture_output=True)
        self.assertEqual(json.loads(p.stdout)["status"],"PARTIAL")
        self.assertEqual(p.returncode,2)
