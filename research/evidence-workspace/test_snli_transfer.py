import json
import unittest
from collections import Counter
from hashlib import sha256
from pathlib import Path

from snli_transfer import CASES, HEADER, roster, summarize, verify
from pilot import wire
from select_snli import select_rows
from test_relation_specialization import fake


class SnliTransferTest(unittest.TestCase):
    def test_hash_selection_excludes_only_unlabeled(self):
        rows=[(i,"premise "+str(i),"hypothesis "+str(i),i%4-1) for i in range(80)]
        selected=select_rows(rows,3)
        expected=[]
        for label in (0,1,2):
            candidates=[r for r in rows if r[3]==label]
            expected.extend(sorted(candidates,key=lambda r:(sha256(
                ("theseus-snli-v1:"+str(r[0])).encode()).hexdigest(),r[0]))[:3])
        self.assertEqual(selected,expected)
        self.assertEqual(select_rows(list(reversed(rows)),3),expected)

    def test_frozen_labels_and_matched_request(self):
        source=json.loads((Path(__file__).parent/"snli"/"sample.json").read_bytes())
        self.assertEqual(Counter(c["gold"] for c in CASES),{"S":10,"N":10,"C":10})
        self.assertEqual(len({x["row"] for x in source}),30)
        mapping={0:"S",1:"N",2:"C"}
        self.assertEqual([(c["evidence"],c["claim"],c["gold"]) for c in CASES],
                         [(x["premise"],x["hypothesis"],mapping[x["label"]]) for x in source])
        requests=roster()
        self.assertEqual(len(requests),60)
        for i in range(0,len(requests),2):
            a,b=requests[i:i+2]
            self.assertEqual(a["case"],b["case"])
            self.assertNotEqual(a["arm"],b["arm"])
            self.assertEqual(a["payload"]["messages"][1],b["payload"]["messages"][1])
            self.assertNotIn("gold",json.loads(a["payload"]["messages"][1]["content"]))

    def test_receipt_complete_and_malformed(self):
        gold={c["id"]:c["gold"] for c in CASES}
        rows=[fake(req,gold[req["case"]]) for req in roster()]
        h=dict(kind="header",**HEADER,source_sha="a"*40,run_id="12",run_attempt="1")
        def encode(rs):
            return b"\n".join(wire(r) for r in [h,*rs,dict(kind="summary",result=summarize(rs))])+b"\n"
        result=verify(encode(rows))
        self.assertEqual(result["status"],"COMPLETE")
        self.assertEqual(result["result"]["matched"]["both_correct"],30)
        self.assertEqual(result["result"]["guarded"]["calls"],30)
        self.assertEqual(verify(encode(rows[:3]))["status"],"PARTIAL")
        rows[-1]["raw"]="Y"
        self.assertEqual(verify(encode(rows))["status"],"PARTIAL")
