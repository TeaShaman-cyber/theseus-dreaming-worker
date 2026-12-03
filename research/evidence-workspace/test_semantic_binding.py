"""Research controls for anchored candidates and choice protocol."""
import hashlib
import unittest
from unittest.mock import Mock

import semantic_binding as s


class SemanticBindingTest(unittest.TestCase):
    def test_roster_and_strict_preserved(self):
        rows=s.build_roster()
        self.assertEqual(len(rows),96)
        self.assertEqual(len({r["id"] for r in rows}),96)
        for r in rows:
            strict=s.b.bind_record(r)
            if strict:
                self.assertEqual(r["route"],"strict")
                self.assertEqual(r["candidates"],[strict])

    def test_candidates_are_source_anchored(self):
        for r in s.build_roster():
            self.assertLessEqual(len(r["candidates"]),s.MAX_CANDIDATES)
            for c in r["candidates"]:
                self.assertEqual(c["source_sha"],hashlib.sha256(r["text"].encode()).hexdigest())
                for span in c["spans"].values():
                    self.assertEqual(span["text"],r["text"][span["start"]:span["end"]])

    def test_range_point_and_decimal(self):
        rows={r["id"]:r for r in s.build_roster()}
        r=rows["fresh-range-en"]
        self.assertIn(r["gold"],[c["fields"] for c in r["candidates"]])
        self.assertIn("52",[c["fields"]["lower"] for c in r["candidates"]])
        r=rows["fresh-decimal-ru"]
        self.assertIn(r["gold"],[c["fields"] for c in r["candidates"]])

    def test_missing_scope_and_overflow_bypass(self):
        r=s.prepare(dict(id="x",kind="observation",language="en",text="p95 42 ms."))
        self.assertEqual(r["route"],"no-candidate")
        text=" ".join("R"+str(i) for i in range(13))+" p95 42 ms"
        r=s.prepare(dict(id="x",kind="observation",language="en",text=text))
        self.assertEqual(r["route"],"overflow")
        self.assertEqual(r["candidates"],[])
        client=Mock()
        self.assertEqual(s.observe(client,r,None)["decision"],"DEFER")
        self.assertFalse(client.mock_calls)

    def test_gold_not_sent(self):
        r=next(r for r in s.build_roster() if r["route"]=="model")
        self.assertEqual(s.request(r),s.request(dict(r,gold={"secret":"unrelated"})))
        self.assertNotIn(r["id"],str(s.request(r)))

    def test_explicit_abstention_and_bad_choice(self):
        r=next(r for r in s.build_roster() if r["route"]=="model")
        self.assertIsNone(s.selected(r,"DEFER"))
        with self.assertRaises(ValueError):
            s.selected(r,"invented")

    def test_strict_bypass_no_model(self):
        r=next(r for r in s.build_roster() if r["route"]=="strict")
        client=Mock()
        row=s.observe(client,r,None)
        self.assertEqual(s.validate_row(r,row),"C1")
        self.assertFalse(client.mock_calls)

    def test_candidate_replay(self):
        self.assertEqual(s.roster(),s.build_roster())
        report=s.baselines()
        self.assertEqual(report["records"],96)
        self.assertEqual(report["model_questions"],sum(r["route"]=="model" for r in s.roster()))

    def test_exact_frozen_controls(self):
        import json
        report=s.baselines()
        self.assertEqual(report,json.loads((s.ARCHIVE/"baselines.json").read_bytes()))
        self.assertEqual(report["routes"],dict(model=52,strict=23,overflow=2,**{"no-candidate":19}))
        self.assertEqual(report["oracle"]["counts"]["all"],dict(exact=49,missed_binding=1,valid_abstention=46))
        self.assertEqual(s.header()["max_physical_calls"],104)

    def test_raw_readout_identity_and_partial_summary(self):
        import math
        from tdecision_probe import wire
        r=next(r for r in s.roster() if r["route"]=="model")
        labels=s.labels(r)
        n=len(labels)
        probs=dict.fromkeys(labels,1/(2*n-1))
        probs["DEFER"]=n/(2*n-1)
        ids=list(range(100,100+n))
        prompt=[4,5,6]
        row=dict(case=r["id"],kind="model",request_sha=s.request_sha(r),
                 prompt_ids=prompt,prompt_sha=s.digest(wire(prompt)),vocab=1000,label_ids=ids,
                 attempts=[dict(n_probs=256,tokens_evaluated=3,tokens_predicted=1,
                                scores=[(math.log(.5*probs[k]),i) for k,i in zip(labels,ids)],latency_ns=4)],
                 answer=dict(type="choice",choice="DEFER",probabilities=probs,
                             confidence=(n*probs["DEFER"]-1)/(n-1),x_label_mass=.5))
        self.assertEqual(s.validate_row(r,row),"DEFER")
        with self.assertRaises(ValueError):
            s.validate_row(r,dict(row,request_sha="0"*64))
        self.assertEqual(s.summarize([])["observed_rows"],0)
        self.assertEqual(s.summarize([])["result"]["pairs"],{})

    def test_exact_model_archive(self):
        import json
        import subprocess
        import sys
        archive=s.ARCHIVE
        manifest=(archive/"SHA256SUMS").read_bytes()
        self.assertEqual(hashlib.sha256(manifest).hexdigest(),
                         "86b67a9ee6f4c1cedc73dc775cd8b040a363f345c0fbf70ee574bfa110a4f98d")
        entries=[line.split("  ",1) for line in manifest.decode().splitlines()]
        self.assertEqual(len(entries),len({name for _,name in entries}))
        self.assertEqual({name for _,name in entries},
                         {f.name for f in archive.iterdir() if f.is_file() and f.name not in ("README.md","SHA256SUMS")})
        for sha,name in entries:
            self.assertEqual(hashlib.sha256((archive/name).read_bytes()).hexdigest(),sha)
        raw=(archive/"receipt.jsonl").read_bytes()
        head=json.loads(raw.splitlines()[0])
        self.assertEqual((head["source_sha"],head["run_id"],head["run_attempt"]),
                         ("d186cee52a6ba1baac1a680dbffc3c440bf8faf2","47178053732","1"))
        result=s.verify(raw)
        self.assertEqual(result["status"],"COMPLETE")
        self.assertEqual(result,json.loads((archive/"summary.json").read_bytes()))
        self.assertEqual(subprocess.check_output([sys.executable,"-B",str(archive/"independent.py")]),
                         (archive/"audit.json").read_bytes())
