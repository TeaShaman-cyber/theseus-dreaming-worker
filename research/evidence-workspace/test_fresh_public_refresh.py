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

    def test_downstream_uses_exact_existing_packet_prompt(self):
        import json
        import public_refresh_hosted as h
        import public_refresh_packet as p
        c=f.residual()[0]
        new=json.loads(h.wire("super",c,protocol=p.FRESH_PROTOCOL))
        previous=json.loads(h.wire("super",p.utility.roster()[0],protocol=p.PROTOCOL))
        self.assertEqual(new["messages"][0],previous["messages"][0])
        self.assertEqual({k:v for k,v in new.items() if k!="messages"},
                         {k:v for k,v in previous.items() if k!="messages"})
        self.assertEqual(json.loads(new["messages"][1]["content"]),
                         old.request(c,"hindsight")["state"])
        with self.assertRaises(ValueError):
            h.wire("super",c,protocol=p.PROTOCOL)
        with self.assertRaises(ValueError):
            h.wire("super",p.utility.roster()[0],protocol=p.FRESH_PROTOCOL)

    def test_fresh_packet_binding_and_fail_closed(self):
        import public_refresh_packet as p
        c=f.residual()[0]
        row=p.parse(c,"RETAIN | Unchanged result.","stop",protocol=p.FRESH_PROTOCOL)
        self.assertEqual(row["fixture_sha"],f.FIXTURE_SHA)
        self.assertEqual(row["support_status"],"UNASSESSED")
        self.assertEqual([x["id"] for x in row["input_packet"]],[c["prior"],c["event"]])
        self.assertNotIn("source_refs",row)
        self.assertIsNone(p.parse(c,"RETAIN | Unchanged result.","length",protocol=p.FRESH_PROTOCOL))
        with self.assertRaises(ValueError):
            p.parse(dict(c,event=c["prior"]),"RETAIN | Unchanged result.","stop",protocol=p.FRESH_PROTOCOL)

    def test_receipt_header_requires_execution_identity(self):
        import json
        head=dict(plan=f.plan(),source_sha="a"*40,
                  before=dict(day="2026-12-04",neurons=0,calls=0))
        data=(json.dumps(head)+"\n").encode()
        self.assertEqual(f.verify(data)["result"]["status"],"PARTIAL")
        head["source_sha"]="unknown"
        with self.assertRaises(ValueError):
            f.verify((json.dumps(head)+"\n").encode())

    def test_completed_transfer_archive(self):
        import json
        import subprocess
        import sys
        p=f.ARCHIVE
        manifest=(p/"SHA256SUMS").read_bytes()
        self.assertEqual(f.digest(manifest),"2fd3aa01325b34a305846709ec6b3b0004b5747b4bdc30c6f42de76b03f86ffb")
        for line in manifest.decode().splitlines():
            expected,name=line.split("  ",1)
            self.assertEqual(f.digest((p/name).read_bytes()),expected)
        self.assertEqual(subprocess.check_output([sys.executable,"-B",str(p/"compare_fresh.py")]),
                         (p/"comparison.json").read_bytes())
        d=json.loads((p/"comparison.json").read_bytes())
        self.assertEqual(d["status"],"COMPLETE")
        self.assertEqual(d["strategies"]["clef"]["useful_updates_lost"],0)
