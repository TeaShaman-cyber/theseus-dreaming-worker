import unittest
from collections import Counter
import copy
from bilingual_nli import CASES, header, summarize, verify
from nli_encoder import LABELS, pair_digest, wire

def rows():
    return [dict(case=c["id"],pair_sha=pair_digest(c),
                 logits=[2 if l==c["gold"] else 0 for l in LABELS],
                 ids=[1,10,2,20,2],mask=[1]*5,types=[0,0,0,1,1],
                 latency_ns=100) for c in CASES]

def receipt(rs):
    h=dict(**header(),source_sha="a"*40,init_ns=1,peak_rss_kib=1)
    return b"\n".join(wire(r) for r in [h,*rs,dict(kind="summary",result=summarize(rs))])+b"\n"

class BilingualTest(unittest.TestCase):
    def test_matched_balanced_pairs(self):
        self.assertEqual(len(CASES),36)
        for lang in ("en","ru"):
            self.assertEqual(Counter(c["gold"] for c in CASES if c["suite"]==lang),
                             {"S":6,"C":6,"N":6})
        for i in range(0,36,2):
            a,b=CASES[i:i+2]
            self.assertEqual(a["id"].rsplit("/",1)[0],b["id"].rsplit("/",1)[0])
            self.assertEqual(a["gold"],b["gold"])
            self.assertNotEqual(a["suite"],b["suite"])
            self.assertNotEqual(a["premise"],b["premise"])
    def test_perfect_partial_and_wrong_agreement(self):
        rs=rows()
        self.assertEqual(verify(receipt(rs))["status"],"COMPLETE")
        self.assertEqual(summarize(rs)["paired"]["both_correct"],18)
        self.assertEqual(verify(receipt(rs[:1]))["status"],"PARTIAL")
        wrong=next(l for l in LABELS if l!=CASES[0]["gold"])
        for r in rs[:2]:
            r["logits"]=[2 if l==wrong else 0 for l in LABELS]
        s=summarize(rs)["paired"]
        self.assertEqual((s["agree"],s["both_correct"],s["both_wrong_agree"]),(18,17,1))
        bad=copy.deepcopy(rs)
        bad[0]["pair_sha"]="0"*64
        with self.assertRaises(ValueError):
            summarize(bad)

    def test_partial_cli_has_nonzero_status(self):
        import json
        import subprocess
        import sys
        import bilingual_nli
        p=subprocess.run([sys.executable,"-B",bilingual_nli.__file__,"verify"],
                         input=receipt(rows()[:1]),capture_output=True)
        self.assertEqual(json.loads(p.stdout)["status"],"PARTIAL")
        self.assertEqual(p.returncode,2)

    def test_tied_logits_do_not_count_as_agreement(self):
        rs=rows()
        for row in rs[:2]:
            row["logits"]=[1,1,1]
        s=summarize(rs)
        self.assertEqual(s["paired"],dict(observed=18,agree=17,both_correct=17,both_wrong_agree=0))
        self.assertEqual(s["en"]["raw"]["unresolved"],1)
        self.assertEqual(s["ru"]["raw"]["unresolved"],1)
