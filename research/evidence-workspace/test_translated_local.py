import unittest
from translated_local import CASES, encoder_header, encoder_summary, encoder_verify, hs_header, hs_summary, hs_verify
from azure_translation import RUSSIAN, translations, ARCHIVE
from nli_encoder import LABELS, pair_digest, wire
from hindsight_sufficiency import request_sha, LEVELS
import json

class TranslatedTest(unittest.TestCase):
    def test_exact_frozen_mapping(self):
        mapping=translations(json.loads((ARCHIVE/"translation.json").read_bytes()))
        self.assertEqual(len(CASES),18)
        for c,r in zip(CASES,RUSSIAN):
            self.assertEqual(c,dict(r,premise=mapping[r["premise"]],hypothesis=mapping[r["hypothesis"]]))
    def test_encoder_receipt(self):
        rows=[dict(case=c["id"],pair_sha=pair_digest(c),logits=[2 if x==c["gold"] else 0 for x in LABELS],
                   ids=[1,10,2,20,2],mask=[1]*5,types=[0,0,0,1,1],latency_ns=1) for c in CASES]
        h=dict(**encoder_header(),source_sha="a"*40,init_ns=1,peak_rss_kib=1)
        def data(rs):
            return b"\n".join(wire(r) for r in [h,*rs,dict(kind="summary",result=encoder_summary(rs))])
        self.assertEqual(encoder_verify(data(rows))["status"],"COMPLETE")
        self.assertEqual(encoder_verify(data(rows[:1]))["status"],"PARTIAL")
        self.assertEqual(encoder_summary(rows)["all"]["raw"]["correct"],18)
    def test_hindsight_receipt(self):
        rows=[]
        for c in CASES:
            g=c["gold"];level=0 if g=="N" else 2
            rows.append(dict(case=c["id"],arm="joint",request_sha=request_sha(c,"joint"),latency_ns=1,
              response=dict(model="hs-decide-1-flash",usage=dict(input_tokens=100,output_tokens=0),
                 answers=dict(relation=dict(type="choice",choice=g,confidence=1.,probabilities={k:float(k==g) for k in LABELS}),
                    sufficient=dict(type="score",score=level,confidence=1.,legend=dict(zip(("0","1","2"),LEVELS)),
                       probabilities={str(k):float(k==level) for k in range(3)})))))
        h=dict(**hs_header(),source_sha="a"*40,run_id="12",run_attempt="1",init_ns=1)
        def data(rs):
            return b"\n".join(wire(r) for r in [h,*rs,dict(kind="summary",result=hs_summary(rs))])
        self.assertEqual(hs_verify(data(rows))["status"],"COMPLETE")
        self.assertEqual(hs_verify(data(rows[:1]))["status"],"PARTIAL")
        self.assertEqual(hs_summary(rows)["neutral_deferred"],6)
        self.assertEqual(hs_summary(rows)["correct_decisive"],12)
