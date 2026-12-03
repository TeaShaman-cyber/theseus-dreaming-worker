import copy
import io
import math
import unittest
from unittest.mock import Mock

import tdecision_packets as t


class PacketSufficiencyTest(unittest.TestCase):
    def row(self):
        p=next(x for x in t.roster() if x["texts"])
        labels=list(t.LABELS)
        probs=[.6,.3,.1]
        ids=[101,102,103]
        prompt=[4,5,6]
        r=dict(t.identity(p),kind="model",request_sha=t.request_sha(p),
               prompt_ids=prompt,prompt_sha=t.digest(t.wire(prompt)),label_ids=ids,vocab=1000,
               attempts=[dict(n_probs=256,tokens_evaluated=3,tokens_predicted=1,
                              scores=[(math.log(.5*v),i) for v,i in zip(probs,ids)],latency_ns=4)],
               answer=dict(type="choice",choice=labels[0],probabilities=dict(zip(labels,probs)),
                           confidence=.4,x_label_mass=.5))
        return p,r

    def test_frozen_roster(self):
        packets=t.roster()
        self.assertEqual(len(packets),75)
        self.assertEqual(len({(p["query"],p["arm"]) for p in packets}),75)
        self.assertEqual(sum(not p["texts"] for p in packets),8)
        self.assertEqual(t.header()["max_physical_calls"],134)
        for lang in ("en","ru"):
            self.assertEqual(sorted(p["gold"] for p in packets if p["arm"]=="fresh" and p["language"]==lang),
                             sorted(["FULL","PARTIAL","NONE"]*4))

    def test_gold_and_prior_never_reach_model(self):
        for p in t.roster():
            if not p["texts"]:
                continue
            changed=dict(p,gold="impossible",query="changed",prior="changed",language="changed")
            self.assertEqual(t.request(p),t.request(changed))
            self.assertEqual(t.request_sha(p),t.request_sha(changed))

    def test_empty_bypass_is_not_a_model_call(self):
        p=next(x for x in t.roster() if not x["texts"])
        client=Mock()
        r=t.observe(client,p,io.BytesIO())
        self.assertEqual(t.validate_row(p,r),"NONE")
        self.assertEqual(client.mock_calls,[])
        with self.assertRaises(ValueError):
            t.validate_row(p,dict(r,attempts=[]))

    def test_three_class_readout_and_identity(self):
        p,r=self.row()
        self.assertEqual(t.validate_row(p,r),"FULL")
        with self.assertRaises(ValueError):
            t.validate_row(p,dict(r,request_sha="0"*64))
        bad=copy.deepcopy(r)
        bad["answer"]["probabilities"]["FULL"]=.9
        with self.assertRaises(ValueError):
            t.validate_row(p,bad)
        bad=copy.deepcopy(r)
        bad["attempts"][0]["scores"].pop()
        with self.assertRaises(ValueError):
            t.validate_row(p,bad)

    def test_tie_is_defer_not_none(self):
        p,r=self.row()
        r["attempts"][0]["scores"]=[(math.log(.5/3),i) for i in r["label_ids"]]
        r["answer"].update(probabilities=dict.fromkeys(t.LABELS,1/3),confidence=0.)
        self.assertEqual(t.validate_row(p,r),"DEFER")

    def test_partial_receipt_does_not_claim_coverage(self):
        p,r=self.row()
        self.assertEqual(p,t.roster()[0])
        result=t.summarize([r])
        self.assertEqual(result["observed_packets"],1)
        self.assertEqual(result["physical_calls"],1)
        self.assertEqual(sum(result["cohorts"]["fresh"]["confusion"].values()),0)
        with self.assertRaises(ValueError):
            t.summarize([r,r])


if __name__=="__main__":
    unittest.main()
