import copy
import math
import unittest

import tdecision_probe as t


class TDecisionProtocolTest(unittest.TestCase):
    def row(self):
        lang, case, qid = t.roster()[0]
        ids = [101, 102, 103]
        prompt = [4, 5, 6]
        logs = [[math.log(.1), 101], [math.log(.2), 102], [math.log(.3), 103]]
        return dict(language=lang, case=case["id"], question=qid,
                    request_sha=t.request_sha(case, qid), prompt_ids=prompt,
                    prompt_sha=t.digest(t.wire(prompt)), label_ids=ids, vocab=1000,
                    attempts=[dict(n_probs=256, tokens_evaluated=3,
                                   tokens_predicted=1, scores=logs, latency_ns=4)],
                    answer=dict(type="choice", choice="N", probabilities={"S":1/6,"C":1/3,"N":.5},
                                confidence=.25, x_label_mass=.6))

    def test_exact_frozen_roster_and_no_gold(self):
        order=t.roster()
        self.assertEqual(len(order),108)
        self.assertEqual(len({(lang,c["id"],qid) for lang,c,qid in order}),108)
        for lang,c,qid in order:
            req=t.request(c,qid)
            self.assertEqual(list(req["questions"]),[qid])
            self.assertNotIn("gold",req)
            self.assertIsInstance(req["state"],str)
        self.assertEqual(t.header()["max_physical_calls"],216)

    def test_raw_distribution_recomputed(self):
        row=self.row()
        self.assertEqual(t.validate_row(*t.roster()[0],row),"N")
        bad=copy.deepcopy(row)
        bad["answer"]["probabilities"]["N"]=.9
        with self.assertRaises(ValueError):
            t.validate_row(*t.roster()[0],bad)
        bad=copy.deepcopy(row)
        bad["request_sha"]="0"*64
        with self.assertRaises(ValueError):
            t.validate_row(*t.roster()[0],bad)
        bad=copy.deepcopy(row)
        bad["attempts"][0]["scores"].pop()
        with self.assertRaises(ValueError):
            t.validate_row(*t.roster()[0],bad)

    def test_only_one_explicit_missing_label_retry(self):
        row=self.row()
        first=copy.deepcopy(row["attempts"][0])
        first["scores"].pop()
        second=copy.deepcopy(row["attempts"][0])
        second["n_probs"]=1000
        row["attempts"]=[first,second]
        self.assertEqual(t.validate_row(*t.roster()[0],row),"N")
        row["attempts"][0]["scores"]=second["scores"]
        with self.assertRaises(ValueError):
            t.validate_row(*t.roster()[0],row)
        row["attempts"]=[first,second,second]
        with self.assertRaises(ValueError):
            t.validate_row(*t.roster()[0],row)

    def test_ties_and_partial_policy_not_neutral(self):
        self.assertIsNone(t.unique_winner({"S":.5,"C":.5,"N":0}))
        self.assertEqual(t.policy("S",1),"DEFER")
        self.assertEqual(t.policy("N",2),"DEFER")
        result=t.summarize([self.row()])
        self.assertEqual(result["observed_questions"],1)
        self.assertEqual(result["languages"]["en"]["observed"],0)
        self.assertEqual(result["physical_calls"],1)

    def test_prompt_and_label_identity_bounds(self):
        row=self.row()
        row["prompt_ids"]=[1]*1025
        row["prompt_sha"]=t.digest(t.wire(row["prompt_ids"]))
        with self.assertRaises(ValueError):
            t.validate_row(*t.roster()[0],row)
        row=self.row()
        row["label_ids"]=[101,101,103]
        with self.assertRaises(ValueError):
            t.validate_row(*t.roster()[0],row)
        row=self.row()
        row["attempts"][0]["tokens_evaluated"]=2
        with self.assertRaises(ValueError):
            t.validate_row(*t.roster()[0],row)


if __name__=="__main__":
    unittest.main()
