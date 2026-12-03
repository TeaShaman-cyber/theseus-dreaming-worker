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
