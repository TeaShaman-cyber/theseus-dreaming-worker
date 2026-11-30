import unittest
from fixtures import CASES, eligible
from workspace import Workspace, decision, report

class EvidenceWorkspace(unittest.TestCase):
    def test_scoped_query_matches_independent_oracle_and_manual_gold(self):
        for case in CASES:
            with self.subTest(case=case["id"]), Workspace(case) as db:
                rows=db.all_eligible()
                self.assertEqual(rows,eligible(case))
                self.assertEqual(decision(rows,db.counts())[0],case["gold"])
                self.assertEqual(db.full(),case["rows"])
                self.assertTrue(all(x["id"] in {r["id"] for r in case["rows"]} for x in rows))
    def test_hidden_conflict_changes_naive_allow_and_guard_blocks_it(self):
        case=next(c for c in CASES if c["id"]=="hidden-conflict")
        with Workspace(case) as db:
            first=db.initial()
            self.assertEqual(decision(first,db.counts(),guard=False)[0],"ALLOW")
            self.assertIsNone(decision(first,db.counts())[0])
            self.assertEqual(db.omitted(first),["A"])
            visible=db.lookup("A",first)
            self.assertEqual(decision(visible,db.counts())[0],"DEFER")
            self.assertEqual(db.omitted(visible),[])
    def test_wrong_scope_and_missing_are_not_counterevidence(self):
        for name,expected in [("scope-decoys","ALLOW"),("missing","DEFER")]:
            case=next(c for c in CASES if c["id"]==name)
            with Workspace(case) as db:
                self.assertEqual(decision(db.all_eligible(),db.counts())[0],expected)
                self.assertTrue(all(r["revision"]=="r7" for r in db.all_eligible()))
    def test_read_only_surface_and_duplicate_scope(self):
        with Workspace(CASES[0]) as db:
            for command in ["A; DROP TABLE evidence","read_csv('/etc/passwd')","",None]:
                with self.subTest(command=command),self.assertRaises(ValueError):
                    db.lookup(command,db.initial())
            with self.assertRaises(ValueError):db.lookup("A",db.all_eligible()+db.all_eligible())
        with self.assertRaises(ValueError):
            Workspace({**CASES[0],"rows":CASES[0]["rows"]+[CASES[0]["rows"][0]]})
    def test_deterministic_negative_and_complete_controls(self):
        r=report()
        self.assertEqual(r["cases"],6)
        self.assertEqual(r["complete_correct"],6)
        self.assertEqual(r["adaptive_correct"],6)
        self.assertGreater(r["naive_unsupported_allow"],0)
        self.assertEqual(r["guarded_unsupported_allow"],0)
        self.assertLess(r["complete_bytes"],r["full_bytes"])

if __name__=="__main__":unittest.main()
