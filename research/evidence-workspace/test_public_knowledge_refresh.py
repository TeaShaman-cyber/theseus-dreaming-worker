"""Public-record scoped reuse controls; no production state."""
import hashlib
import unittest
from unittest.mock import Mock

import public_knowledge_refresh as r


class PublicRefreshTest(unittest.TestCase):
    def test_exact_frozen_roster(self):
        rows=r.roster()
        self.assertEqual(len(rows),14)
        self.assertEqual(sum(r.exact_replay(c) for c in rows),3)
        self.assertEqual(sum(c["gold"]=="REVIEW" for c in rows),7)
        for c in rows:
            for s in (c["prior_record"],c["event_record"]):
                self.assertEqual(hashlib.sha256(s["text"].encode()).hexdigest(),s["text_sha256"])

    def test_same_prompt_across_backends_and_no_gold(self):
        for c in r.roster():
            if r.exact_replay(c):
                continue
            t=r.request(c,"tdecision")
            h=r.request(c,"hindsight")
            self.assertEqual(dict(t,model=h["model"]),h)
            self.assertEqual(t,r.request(dict(c,gold="secret",rationale="secret"),"tdecision"))
            self.assertNotIn("secret",str(t))

    def test_exact_replay_bypasses_both_models(self):
        c=next(c for c in r.roster() if r.exact_replay(c))
        client=Mock()
        for backend in r.BACKENDS:
            self.assertEqual(r.observe(client,c,backend,None),r.replay_row(c))
        self.assertFalse(client.mock_calls)

    def test_identical_values_not_identical_evidence(self):
        c=next(c for c in r.roster() if c["id"]=="recheck-same-counts")
        self.assertFalse(r.exact_replay(c))
        self.assertEqual(c["gold"],"REVIEW")

    def test_conservative_routing_and_baselines(self):
        self.assertEqual(r.route("UNCERTAIN"),"REVIEW")
        self.assertEqual(r.route("REUSE"),"REUSE")
        rows=r.roster()
        b=r.baselines(rows)
        self.assertEqual(b["exact_identity"]["safe_reuse"],3)
        self.assertEqual(b["exact_identity"]["missed_review"],0)
        self.assertEqual(b["always_review"]["review_calls"],14)
        self.assertEqual(b["oracle"]["safe_reuse"],7)

    def test_invalid_or_partial_never_claims_complete(self):
        self.assertEqual(r.summarize([],"tdecision")["observed_rows"],0)
        c=r.roster()[0]
        with self.assertRaises(ValueError):
            r.validate(c,r.replay_row(c),"tdecision")

    def test_hindsight_receipt_and_tie(self):
        c=r.roster()[0]
        p=dict(REUSE=.1,REVIEW=.8,UNCERTAIN=.1)
        resp=dict(model=r.hs.MODEL,usage=dict(input_tokens=20,output_tokens=0),
                  answers={"refresh":dict(type="choice",choice="REVIEW",probabilities=p,confidence=.7)})
        row=dict(case=c["id"],kind="model",request_sha=r.request_sha(c,"hindsight"),
                 response=resp,latency_ns=10)
        self.assertEqual(r.validate(c,row,"hindsight"),"REVIEW")
        self.assertEqual(r.summarize([row],"hindsight")["physical_calls"],1)
        with self.assertRaises(ValueError):
            r.validate(c,dict(row,request_sha="0"*64),"hindsight")
        resp["answers"]["refresh"].update(choice="REUSE",probabilities=dict.fromkeys(r.LABELS,1/3),confidence=0)
        self.assertEqual(r.route(r.hindsight_choice(resp)),"REVIEW")

    def test_tdecision_receipt(self):
        import math
        c=r.roster()[0]
        p=dict(REUSE=.1,REVIEW=.8,UNCERTAIN=.1)
        ids=[101,102,103]
        prompt=[4,5,6]
        row=dict(case=c["id"],kind="model",request_sha=r.request_sha(c,"tdecision"),
            prompt_ids=prompt,prompt_sha=r.td.digest(r.td.wire(prompt)),vocab=1000,label_ids=ids,
            attempts=[dict(n_probs=256,tokens_evaluated=3,tokens_predicted=1,
                           scores=[(math.log(.5*p[k]),i) for k,i in zip(r.LABELS,ids)],latency_ns=4)],
            answer=dict(type="choice",choice="REVIEW",probabilities=p,confidence=.7,x_label_mass=.5))
        self.assertEqual(r.validate(c,row,"tdecision"),"REVIEW")
        self.assertEqual(r.summarize([row],"tdecision")["physical_calls"],1)
        with self.assertRaises(ValueError):
            r.validate(c,dict(row,prompt_sha="0"*64),"tdecision")

    def test_versioned_context_budget_and_legacy_receipts(self):
        import json
        self.assertEqual(r.header("hindsight")["max_tokens"],1792)
        self.assertEqual(r.header("tdecision",max_tokens=1024)["protocol"],
                         "public-knowledge-refresh-v1")
        for backend in r.BACKENDS:
            p=r.ARCHIVE/"partial-v1"/backend
            self.assertEqual(r.verify((p/"receipt.jsonl").read_bytes(),backend),
                             json.loads((p/"summary.json").read_bytes()))
        with self.assertRaises(ValueError):
            r.header("tdecision",max_tokens=2048)

    def test_long_request_budget_is_local_to_this_protocol(self):
        import math
        c=r.roster()[0]
        p=dict(REUSE=.1,REVIEW=.8,UNCERTAIN=.1)
        ids=[101,102,103]
        prompt=[4]*1067
        row=dict(case=c["id"],kind="model",request_sha=r.request_sha(c,"tdecision"),
            prompt_ids=prompt,prompt_sha=r.td.digest(r.td.wire(prompt)),vocab=1000,label_ids=ids,
            attempts=[dict(n_probs=256,tokens_evaluated=len(prompt),tokens_predicted=1,
                           scores=[(math.log(.5*p[k]),i) for k,i in zip(r.LABELS,ids)],latency_ns=4)],
            answer=dict(type="choice",choice="REVIEW",probabilities=p,confidence=.7,x_label_mass=.5))
        self.assertEqual(r.validate(c,row,"tdecision"),"REVIEW")
        with self.assertRaises(ValueError):
            r.td.validate_readout(row,r.LABELS)
        response=dict(model=r.hs.MODEL,usage=dict(input_tokens=1067,output_tokens=0),
            answers={"refresh":dict(type="choice",choice="REVIEW",probabilities=p,confidence=.7)})
        self.assertEqual(r.hindsight_choice(response),"REVIEW")
        with self.assertRaises(ValueError):
            r.hindsight_choice(response,max_tokens=1024)

    def test_complete_archive_replay_and_original_members(self):
        import json
        import subprocess
        import sys
        archive=r.ARCHIVE
        self.assertEqual(hashlib.sha256((archive/"SHA256SUMS").read_bytes()).hexdigest(),
                         "33160f7e126912f41354f63a075a24ea4bf24abadbda98f77599c84050b0ff5a")
        for line in (archive/"SHA256SUMS").read_text().splitlines():
            digest,name=line.split("  ",1)
            self.assertEqual(hashlib.sha256((archive/name).read_bytes()).hexdigest(),digest)
        for backend in r.BACKENDS:
            p=archive/"complete-v2"/backend
            raw=(p/"receipt.jsonl").read_bytes()
            header=json.loads(raw.splitlines()[0])
            self.assertEqual(header["source_sha"],"1ea9ba7313c36e86008bc030b3adea2b78161bc1")
            result=r.verify(raw,backend)
            self.assertEqual(result["status"],"COMPLETE")
            self.assertEqual(result,json.loads((p/"summary.json").read_bytes()))
            self.assertEqual(result["result"]["observed_rows"],14)
            self.assertEqual(result["result"]["physical_calls"],11)
        self.assertEqual(subprocess.check_output([sys.executable,"-B",str(archive/"independent.py")]),
                         (archive/"audit.json").read_bytes())

    def test_native_context_protocol_preserves_request_identity(self):
        for backend,limit in (("hindsight",131072),("tdecision",2047)):
            h=r.native_header(backend)
            self.assertEqual(h["protocol"],"public-knowledge-refresh-v3")
            self.assertEqual(h["max_tokens"],limit)
            self.assertIsNone(h["harness_request_limit"])
        c=r.roster()[0]
        self.assertEqual(r.request_sha(c,"hindsight"),
                         "aba2da46fff94b28fd35794ebc72b7c1620aa588d761fc9ed9b0577dc7e8a387")
        self.assertEqual(r.request_sha(c,"tdecision"),
                         "1dcb019dfb21f244523fc49262e1e291d7a20a82f821713d7091bab754575b50")

    def test_native_context_archive_replay(self):
        import json
        import subprocess
        import sys
        archive=r.ARCHIVE
        for line in (archive/"native-v3/SHA256SUMS").read_text().splitlines():
            digest,name=line.split("  ",1)
            self.assertEqual(hashlib.sha256((archive/name).read_bytes()).hexdigest(),digest)
        for backend in r.BACKENDS:
            p=archive/"native-v3"/backend
            raw=(p/"receipt.jsonl").read_bytes()
            result=r.verify(raw,backend)
            self.assertEqual(result["status"],"COMPLETE")
            self.assertEqual(result,json.loads((p/"summary.json").read_bytes()))
            self.assertEqual(result["result"]["observed_rows"],14)
        self.assertEqual(subprocess.check_output([sys.executable,"-B",str(archive/"compare_context.py")]),
                         (archive/"context-comparison.json").read_bytes())
