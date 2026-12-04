"""Fresh scoped refresh uses the unchanged decision protocol."""
import unittest
import fresh_public_refresh as f
import public_knowledge_refresh as old


class FreshRefreshTest(unittest.TestCase):
    def test_fresh_scope_and_exact_controls(self):
        rows=f.roster()
        self.assertEqual(len(rows),12)
        self.assertEqual(len(f.residual()),10)
        self.assertEqual(sum(r["gold"]=="REVIEW" for r in rows),7)
        self.assertTrue(all(r["gold"]=="REUSE" for r in rows if old.exact_replay(r)))
        old_hashes={r[k]["text_sha256"] for r in old.roster() for k in ("prior_record","event_record")}
        self.assertTrue(all(r[k]["text_sha256"] not in old_hashes for r in rows for k in ("prior_record","event_record")))

    def test_prompt_keeps_scope_but_not_gold(self):
        a,b=f.roster()[:2]
        self.assertEqual(a["prior"],b["prior"])
        self.assertEqual(a["event"],b["event"])
        self.assertNotEqual(a["gold"],b["gold"])
        self.assertNotEqual(f.request_bytes(a),f.request_bytes(b))
        self.assertEqual(f.request_bytes(a),f.request_bytes(dict(a,gold="SECRET",rationale="SECRET",required="SECRET")))
        self.assertNotIn(b"SECRET",f.request_bytes(a))

    def test_exact_replay_never_calls_model(self):
        with self.assertRaises(ValueError):
            f.request_bytes(f.roster()[-1])

    def test_partial_and_tampered_receipt(self):
        c=f.residual()[0]
        row=dict(case=c["id"],model=f.MODEL,request_sha=f.digest(f.request_bytes(c)),
            latency_ns=100,response=dict(success=True,errors=[],result=dict(model=f.MODEL,
                answers={"refresh":dict(type="choice",choice="REUSE",
                    probabilities=dict(REUSE=.8,REVIEW=.1,UNCERTAIN=.1))},
                usage=dict(input_tokens=100,output_tokens=0))))
        r=f.summarize([row])
        self.assertEqual(r["status"],"PARTIAL")
        self.assertEqual(r["outcomes"]["safe_reuse"],3)
        self.assertEqual(r["observed_calls"],1)
        with self.assertRaises(ValueError):
            f.summarize([dict(row,request_sha="bad")])
