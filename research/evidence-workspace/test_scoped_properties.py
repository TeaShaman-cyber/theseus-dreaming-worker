"""Conditional comparison of already bound report properties."""
import hashlib
import unittest

import scoped_properties as p


class ScopeTest(unittest.TestCase):
    def setUp(self):
        self.sources={k:dict(text=t,text_sha256=hashlib.sha256(t.encode()).hexdigest())
                      for k,t in (("before","closed; revision A"),("after","closed; revision B"))}
        self.scope=[["experiment","disposition","reported"]]

    def row(self,source,prop,value,quote,role="reported",subject="experiment"):
        record=self.sources[source]
        i=record["text"].index(quote)
        return dict(source=source,key=[subject,prop,role],value=value,
                    source_sha=record["text_sha256"],span=[i,i+len(quote)],quote=quote)

    def compare(self,rows,scope=None,coverage="COMPLETE"):
        return p.compare(self.sources,"before","after",scope or self.scope,rows,coverage)

    def test_revision_change_does_not_change_disposition(self):
        rows=[self.row("before","disposition","closed","closed"),
              self.row("after","disposition","closed","closed"),
              self.row("before","revision","A","revision A"),
              self.row("after","revision","B","revision B")]
        self.assertEqual(self.compare(rows)["decision"],"SAME_REPORTED_PROPERTIES")
        result=self.compare(rows,[["experiment","revision","reported"]])
        self.assertEqual(result["decision"],"REVIEW")
        self.assertEqual(result["properties"][0]["relation"],"DIFFERENT")

    def test_missing_incoming_is_not_unchanged(self):
        self.assertEqual(self.compare([self.row("before","disposition","closed","closed")])["decision"],
                         "UNRESOLVED")

    def test_new_observation_is_not_state_transition(self):
        result=self.compare([self.row("after","disposition","closed","closed")])
        self.assertEqual(result["decision"],"REVIEW")
        self.assertEqual(result["properties"][0]["relation"],"NEW_OBSERVATION")

    def test_evidence_roles_and_subjects_do_not_mix(self):
        a=self.row("before","disposition","closed","closed")
        for b in (self.row("after","disposition","closed","closed",role="proposal"),
                  self.row("after","disposition","closed","closed",subject="other")):
            self.assertEqual(self.compare([a,b])["decision"],"UNRESOLVED")

    def test_conflict_and_partial_coverage_do_not_imply_equality(self):
        a=self.row("before","disposition","closed","closed")
        b=self.row("after","disposition","closed","closed")
        self.assertEqual(self.compare([a,b,dict(b,value="open")])["decision"],"UNRESOLVED")
        for coverage in ("PARTIAL","STALE"):
            self.assertEqual(self.compare([a,b],coverage=coverage)["decision"],"UNRESOLVED")

    def test_unresolved_sibling_remains_visible_when_review_needed(self):
        rows=[self.row("before","revision","A","revision A"),self.row("after","revision","B","revision B")]
        r=self.compare(rows,[["experiment","revision","reported"],*self.scope])
        self.assertEqual(r["decision"],"REVIEW")
        self.assertEqual([x["relation"] for x in r["properties"]],["DIFFERENT","UNRESOLVED"])

    def test_invalid_span_and_source_hash_rejected(self):
        a=self.row("before","disposition","closed","closed")
        for b in (dict(a,source_sha="bad"),dict(a,span=[0,5]),dict(a,source="other"),dict(a,value="")):
            with self.assertRaises(ValueError):
                self.compare([b])

    def test_completed_scope_archive(self):
        import json
        from pathlib import Path
        import subprocess
        import sys
        folder=Path(__file__).resolve().parents[1]/"runs/20261204-scoped-property-binding"
        for line in (folder/"SHA256SUMS").read_text().splitlines():
            expected,name=line.split("  ",1)
            self.assertEqual(hashlib.sha256((folder/name).read_bytes()).hexdigest(),expected)
        output=subprocess.check_output([sys.executable,"-B",str(folder/"compare.py")])
        self.assertEqual(output,(folder/"comparison.json").read_bytes())
        d=json.loads(output)
        self.assertEqual(d["counts"]["original"],dict(REVIEW=7,UNRESOLVED=3,SAME_REPORTED_PROPERTIES=0))
        self.assertEqual(d["counts"]["narrow"]["SAME_REPORTED_PROPERTIES"],3)
        self.assertEqual(d["material_cases_routed"],7)
        self.assertEqual(d["external_model_calls"],0)
