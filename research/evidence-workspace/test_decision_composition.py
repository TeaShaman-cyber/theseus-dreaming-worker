from itertools import product
import unittest
from decision_composition import decisions, analyze, run

class CompositionTest(unittest.TestCase):
    def test_all_rule_states(self):
        for encoder,judge,level in product(("S","C","N",None),("S","C","N",None),(0,1,2,None)):
            actual=decisions(encoder,judge,level)
            e=encoder in ("S","C")
            j=judge in ("S","C") and level==2
            self.assertEqual(actual["encoder"],encoder if e else "DEFER")
            self.assertEqual(actual["judge"],judge if j else "DEFER")
            self.assertEqual(actual["sufficiency"],encoder if e and level==2 else "DEFER")
            self.assertEqual(actual["agreement"],encoder if e and j and encoder==judge else "DEFER")
        with self.assertRaises(ValueError):
            decisions("invalid","S",2)
        with self.assertRaises(ValueError):
            decisions("S","S",True)

    def test_shared_error_and_skip_are_visible(self):
        rows=[
            dict(id="1",gold="N",encoder="C",judge="C",level=2,tokens=10),
            dict(id="2",gold="S",encoder="N",judge="S",level=2,tokens=20),
            dict(id="3",gold="S",encoder="S",judge="C",level=2,tokens=30),
            dict(id="4",gold="C",encoder="C",judge="C",level=2,tokens=40)]
        s=analyze(rows)
        self.assertEqual(s["policies"]["agreement"],dict(correct_decisive=1,false_decisive=1,neutral_deferred=0,decisive_deferred=2,correct=1,observed=4))
        self.assertEqual(s["cascade"],dict(judge_calls=3,skipped_calls=1,judge_tokens=80,skipped_tokens=20))
        self.assertEqual(s["shared_wrong_decisive"],1)
        self.assertEqual(s["agreement_vs_judge"],dict(improved=0,regressed=1,unchanged_correct=1,unchanged_wrong=2))
        with self.assertRaises(ValueError):
            analyze(rows+[rows[0]])
        with self.assertRaises(ValueError):
            analyze([])

    def test_all_archives_complete(self):
        result=run()
        self.assertEqual(set(result["datasets"]),{"engineering","xnli"})
        for d,n,judges in (("engineering",18,{"clef-flash","clef","hindsight"}),("xnli",30,{"clef-flash","clef"})):
            self.assertEqual(set(result["datasets"][d]),judges)
            for arms in result["datasets"][d].values():
                self.assertEqual(set(arms),{"ru","azure","en"})
                for r in arms.values():
                    self.assertEqual(len(r["cases"]),n)
                    self.assertEqual(r["cascade"]["judge_calls"]+r["cascade"]["skipped_calls"],n)
                    self.assertLessEqual(r["policies"]["agreement"]["false_decisive"],r["policies"]["judge"]["false_decisive"])

    def test_archived_replay_and_set_oracle(self):
        import json
        from pathlib import Path
        import hashlib
        archive=Path(__file__).resolve().parents[1]/"runs/20261201-decision-composition/result.json"
        raw=archive.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"38d96227b80153a598d8d2fd65c5af1d8d7cf0a4aa5fdbd163fad450871e48ba")
        self.assertEqual(hashlib.sha256(archive.with_name("result-v1-original.json").read_bytes()).hexdigest(),"f53c6e95c96d9d1e99aa6ec104a60f1167b778f7aacb9cd1b28bdf8167d2acc8")
        result=run()
        self.assertEqual(result,json.loads(raw))
        for dataset in result["datasets"].values():
            for arms in dataset.values():
                for r in arms.values():
                    cases=r["cases"]
                    expected={c["id"]:c["gold"] for c in cases}
                    encoder={c["id"]:c["encoder"] for c in cases if c["encoder"] in ("S","C")}
                    judge={c["id"]:c["judge"] for c in cases if c["level"]==2 and c["judge"] in ("S","C")}
                    sufficient={k:v for k,v in encoder.items() if any(c["id"]==k and c["level"]==2 for c in cases)}
                    agreement=dict(encoder.items() & judge.items())
                    self.assertEqual(r["shared_wrong_decisive"],len(set(agreement.items())-set(expected.items())))
                    for p,decisive in (("encoder",encoder),("judge",judge),("sufficiency",sufficient),("agreement",agreement)):
                        correct=set(decisive.items()) & set(expected.items())
                        neutral={k for k,g in expected.items() if g=="N"}
                        absent=set(expected)-set(decisive)
                        counts=r["policies"][p]
                        self.assertEqual(counts["correct_decisive"],len(correct))
                        self.assertEqual(counts["false_decisive"],len(decisive)-len(correct))
                        self.assertEqual(counts["neutral_deferred"],len(neutral&absent))
                        self.assertEqual(counts["decisive_deferred"],len(absent-neutral))

    def test_equal_ids_do_not_replace_equal_inputs(self):
        from decision_composition import matched_encoder
        from nli_encoder import pair_digest
        case=dict(id="same",premise="evidence",hypothesis="claim")
        self.assertEqual(matched_encoder(("C",pair_digest(case)),case),"C")
        with self.assertRaises(ValueError):
            matched_encoder(("C",pair_digest(case)),dict(case,premise="different"))

    def test_shared_wrong_counts_only_decisive_agreement(self):
        for level in (0,1,2,None):
            for gold in ("S","C","N"):
                with self.subTest(level=level,gold=gold):
                    r=analyze([dict(id="1",gold=gold,encoder="C",judge="C",level=level,tokens=1)])
                    self.assertEqual(r["shared_wrong_decisive"],int(level==2 and gold!="C"))
                    self.assertEqual(r["shared_wrong_decisive"],r["policies"]["agreement"]["false_decisive"])
