import copy
import unittest

from bilingual_nli import CASES
from hindsight_decision_probe import header, request, request_sha, summarize, verify, wire


def perfect_rows():
    return [dict(case=c["id"],request_sha=request_sha(c),latency_ns=10,
                 response=dict(model="hs-decide-1-flash",
                    answers={"relation":dict(type="choice",choice=c["gold"],confidence=1.0,
                            probabilities={k:float(k==c["gold"]) for k in ("S","C","N")})},
                    usage=dict(input_tokens=123,output_tokens=0))) for c in CASES]


def receipt(rows):
    h=dict(**header(),source_sha="a"*40,run_id="12",run_attempt="1",init_ns=1)
    return b"\n".join(wire(r) for r in [h,*rows,dict(kind="summary",result=summarize(rows))])+b"\n"


class HindsightProbeTest(unittest.TestCase):
    def test_request_has_only_primary_pair_and_choices(self):
        for c in CASES:
            r=request(c)
            self.assertEqual(r["state"],dict(evidence=c["premise"],claim=c["hypothesis"]))
            self.assertEqual(set(r["questions"]["relation"]["criteria"]),{"S","C","N"})
            self.assertNotIn("gold",r["state"])

    def test_complete_partial_and_pair_scores(self):
        rows=perfect_rows()
        result=verify(receipt(rows))
        self.assertEqual(result["status"],"COMPLETE")
        self.assertEqual(result["result"]["all"]["correct"],36)
        self.assertEqual(result["result"]["ru"]["neutral_correct"],6)
        self.assertEqual(result["result"]["paired"]["both_correct"],18)
        self.assertEqual(verify(receipt(rows[:1]))["status"],"PARTIAL")

    def test_invalid_identity_and_probability_are_rejected(self):
        rows=perfect_rows()
        for field,value in (("case","wrong"),("request_sha","0"*64),("latency_ns",-1)):
            bad=copy.deepcopy(rows)
            bad[0][field]=value
            with self.assertRaises(ValueError):
                summarize(bad)
        for value in (True, -0.5, 0.6, float("nan")):
            bad=copy.deepcopy(rows)
            bad[0]["response"]["answers"]["relation"]["probabilities"]["S"]=value
            with self.assertRaises(ValueError):
                summarize(bad)
        bad=copy.deepcopy(rows)
        bad[0]["response"]["usage"]["output_tokens"]=1
        with self.assertRaises(ValueError):
            summarize(bad)

    def test_tied_prediction_is_unresolved(self):
        rows=perfect_rows()
        a=rows[0]["response"]["answers"]["relation"]
        a.update(choice="S",confidence=0.25,probabilities={"S":0.5,"C":0.5,"N":0.0})
        self.assertEqual(summarize(rows)["all"]["unresolved"],1)

    def test_tied_pair_does_not_count_as_agreement(self):
        rows=perfect_rows()
        for row in rows[:2]:
            row["response"]["answers"]["relation"].update(
                choice="S",confidence=0.25,probabilities={"S":0.5,"C":0.5,"N":0.0})
        result=summarize(rows)
        self.assertEqual(result["paired"],dict(observed=18,agree=17,both_correct=17,both_wrong_agree=0))
        self.assertEqual(result["all"]["unresolved"],2)
