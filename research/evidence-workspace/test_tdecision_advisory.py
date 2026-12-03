import copy
import unittest
from unittest.mock import patch

import tdecision_advisory as t


class AdvisoryTest(unittest.TestCase):
    def row(self):
        p,v=next((p,v) for p,v in t.roster() if p["ids"])
        r=dict(t.identity(p,v),kind="model",payload_sha=t.payload_sha(p,v),
               preflight_tokens=30,latency_ns=10,response=dict(model=t.MODEL,
                 choices=[dict(message=dict(content="AB"),finish_reason="stop")],
                 usage=dict(prompt_tokens=30,completion_tokens=2,total_tokens=32)))
        return p,v,r

    def test_matched_roster_and_bounds(self):
        roster=t.roster()
        self.assertEqual(len(roster),153)
        self.assertEqual(len({(p["query"],p["arm"],v) for p,v in roster}),153)
        self.assertEqual(sum(not p["ids"] for p,v in roster),24)
        self.assertEqual(t.header()["max_model_calls"],129)

    def test_payload_preserves_candidates_and_omits_gold(self):
        for p,v in t.roster():
            if not p["ids"]:
                continue
            base=t.payload(p,"plain")
            q=t.payload(p,v)
            self.assertEqual(base["messages"][0],q["messages"][0])
            self.assertEqual({k:x for k,x in base.items() if k!="messages"},
                             {k:x for k,x in q.items() if k!="messages"})
            self.assertTrue(q["messages"][1]["content"].startswith(t.source_text(p)))
            self.assertEqual(q,t.payload(dict(p,gold=["secret"],prior="secret"),v))
            self.assertNotIn("secret",str(q))
            if v=="plain":
                self.assertNotIn("Advisory probabilities:",q["messages"][1]["content"])

    def test_sham_and_actual_use_same_advice_field(self):
        p,_=next((p,v) for p,v in t.roster() if p["ids"])
        self.assertEqual(t.advice(p,"sham"),dict.fromkeys(t.LABELS,1/3))
        self.assertEqual(t.advice(p,"actual"),p["advice"])
        self.assertIsNone(t.advice(p,"plain"))

    def test_empty_packet_bypasses_network(self):
        p,v=next((p,v) for p,v in t.roster() if not p["ids"])
        with patch.object(t,"post") as post:
            self.assertEqual(t.observe(p,v,None),t.empty_row(p,v))
        post.assert_not_called()
        self.assertEqual(t.admit(p,v,t.empty_row(p,v)),"deferred_incomplete")

    def test_response_identity_and_accounting(self):
        p,v,r=self.row()
        self.assertIn(t.admit(p,v,r),("grounded","wrong_selection"))
        for bad in (dict(r,payload_sha="0"*64),dict(r,preflight_tokens=29),dict(r,condition="wrong")):
            with self.assertRaises(ValueError):
                t.admit(p,v,bad)
        bad=copy.deepcopy(r);bad["response"]["usage"]["total_tokens"]=99
        with self.assertRaises(ValueError):
            t.admit(p,v,bad)
        bad=copy.deepcopy(r);bad["response"]["choices"][0]["message"]["content"]="AA"
        self.assertEqual(t.admit(p,v,bad),"invalid")

    def test_partial_summary_never_claims_full_coverage(self):
        p,v,r=self.row()
        self.assertEqual((p,v),t.roster()[0])
        result=t.summarize([r])
        self.assertEqual(result["observed_rows"],1)
        self.assertEqual(result["physical_calls"],1)
        self.assertEqual(result["paired"],{})
        with self.assertRaises(ValueError):
            t.summarize([r,r])


if __name__=="__main__":
    unittest.main()
