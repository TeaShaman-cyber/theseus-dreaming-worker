"""Matched downstream proposal and cost-replay controls."""
import unittest
import public_refresh_utility as u


class RefreshUtilityTest(unittest.TestCase):
    def test_frozen_roster_and_no_gold_or_router_output(self):
        cases=u.roster()
        self.assertEqual(len(cases),11)
        self.assertEqual(set(u.rubric()),{c["id"] for c in cases})
        for c in cases:
            self.assertFalse(u.refresh.exact_replay(c))
            self.assertEqual(u.payload(c),u.payload(dict(c,gold="SECRET",rationale="SECRET")))
            self.assertNotIn("SECRET",str(u.payload(c)))

    def test_serialization_and_source_binding(self):
        c=u.roster()[0]
        self.assertEqual(u.parse(c,"RETAIN | Same measured count, not a new experiment. | PI","stop")["source_refs"],
                         [dict(id=c[k],sha256=c[k+"_record"]["text_sha256"]) for k in ("prior","event")])
        for bad in ("UPDATE | invented | Z","UPDATE |  | PI","UPDATE | claim | PI\nextra"):
            self.assertIsNone(u.parse(c,bad,"stop"))
        self.assertIsNone(u.parse(c,"UPDATE | claim | PI","length"))

    def test_cost_replay_never_counts_a_skipped_generation(self):
        costs=dict(calls=1,input_tokens=100,output_tokens=20,latency_ns=10)
        rows=[dict(case="a",costs=costs),dict(case="b",costs=costs)]
        grades={"a":dict(useful_update=True,correct=True),"b":dict(useful_update=False,correct=True)}
        result=u.replay(rows,grades,{"a":"REVIEW","b":"REUSE"},dict(calls=2,input_tokens=50,output_tokens=0,latency_ns=3))
        self.assertEqual(result["generated"],1)
        self.assertEqual(result["useful_updates_retained"],1)
        self.assertEqual(result["useful_updates_lost"],0)
        self.assertEqual(result["total_costs"],dict(calls=3,input_tokens=150,output_tokens=20,latency_ns=13))
        result=u.replay(rows,grades,{"a":"REUSE","b":"REVIEW"},dict.fromkeys(costs,0))
        self.assertEqual(result["useful_updates_lost"],1)

    def test_receipt_identity_and_token_accounting(self):
        c=u.roster()[0]
        row=dict(case=c["id"],payload_sha=u.payload_sha(c),preflight_tokens=1200,latency_ns=4,
                 response=dict(model=u.cpu.MODEL,usage=dict(prompt_tokens=1200,completion_tokens=20,total_tokens=1220),
                     choices=[dict(message=dict(content="RETAIN | Same result. | PI"),finish_reason="stop")]))
        out=u.admit(c,row)
        self.assertEqual(out["candidate"]["action"],"RETAIN")
        self.assertEqual(out["costs"]["input_tokens"],1200)
        with self.assertRaises(ValueError):
            u.admit(c,dict(row,payload_sha="0"*64))
        with self.assertRaises(ValueError):
            u.admit(c,dict(row,preflight_tokens=1199))
        row["response"]["choices"][0]["finish_reason"]="length"
        self.assertIsNone(u.admit(c,row)["candidate"])

    def test_physical_context_not_legacy_budget(self):
        self.assertEqual(u.header()["max_prompt"]+u.header()["max_output"],8192)
        self.assertEqual(u.header()["max_model_calls"],11)
        self.assertEqual(u.payload(u.roster()[0])["max_tokens"],192)
        self.assertEqual(u.summarize([])["observed_rows"],0)

    def test_revised_prompt_removes_literal_template_and_preserves_input(self):
        c=u.roster()[0]
        a=u.payload(c)
        b=u.payload(c,version=2)
        self.assertEqual(a["messages"][1],b["messages"][1])
        self.assertEqual({k:v for k,v in a.items() if k!="messages"},
                         {k:v for k,v in b.items() if k!="messages"})
        self.assertNotIn(" | claim | ",b["messages"][0]["content"])
        self.assertNotEqual(u.payload_sha(c),u.payload_sha(c,version=2))
        self.assertEqual(u.header(version=2)["protocol"],"public-refresh-utility-v2")
        with self.assertRaises(ValueError):
            u.payload(c,version=3)

    def test_paired_archive_replay(self):
        import hashlib
        import json
        import subprocess
        import sys
        p=u.ARCHIVE
        manifest=p/"revised-v2/SHA256SUMS"
        self.assertEqual(hashlib.sha256(manifest.read_bytes()).hexdigest(),
                         "1b34e59b8fecc2064b1c694c8104470ac47a8086046477b24bfad13d88c0c852")
        for path in (p/"SHA256SUMS",manifest):
            for line in path.read_text().splitlines():
                digest,name=line.split("  ",1)
                self.assertEqual(hashlib.sha256((p/name).read_bytes()).hexdigest(),digest)
        for folder in (p,p/"revised-v2"):
            result=u.verify((folder/"receipt.jsonl").read_bytes())
            self.assertEqual(result["status"],"COMPLETE")
            self.assertEqual(result,json.loads((folder/"summary.json").read_bytes()))
        self.assertEqual(subprocess.check_output([sys.executable,"-B",str(p/"paired_audit.py")]),
                         (p/"paired-comparison.json").read_bytes())
