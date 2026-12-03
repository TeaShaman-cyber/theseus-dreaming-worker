"""Frozen scope, exact binding, conservative grammar and provenance controls."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

import quantitative_binding as b

ARCHIVE=Path(__file__).resolve().parents[1]/"runs/20261203-quantitative-binding"
FIXTURE=json.loads((ARCHIVE/"fixture.json").read_bytes())
ROWS={r["id"]:r for r in FIXTURE["records"]}


class BindingTest(unittest.TestCase):
    def test_development_exact_bindings(self):
        for r in ROWS.values():
            if r["cohort"]=="development":
                with self.subTest(id=r["id"]):
                    self.assertEqual(b.bind(r["text"],r["kind"],r["language"])["fields"],r["gold"])

    def test_reject_contextual_ambiguity(self):
        for r in ROWS.values():
            if r["gold"] is None:
                with self.subTest(id=r["id"]):
                    self.assertIsNone(b.bind(r["text"],r["kind"],r["language"]))

    def test_source_spans_and_hash(self):
        for r in ROWS.values():
            value=b.bind(r["text"],r["kind"],r["language"])
            if value is None:
                continue
            self.assertEqual(value["source_sha"],hashlib.sha256(r["text"].encode()).hexdigest())
            self.assertEqual(value["source_text"],r["text"])
            for name,span in value["spans"].items():
                self.assertEqual(span["text"],r["text"][span["start"]:span["end"]])
                self.assertTrue(span["text"])
            self.assertEqual(value["fields"]["revision"],value["spans"]["revision"]["text"])

    def test_scope_and_abstention(self):
        pairs={p["id"]:p for p in FIXTURE["pairs"]}
        for k in ("crossing-en","crossing-ru","negative","at-limit","wrong-revision","wrong-metric","partial","stale","report","negated"):
            with self.subTest(pair=k):
                self.assertEqual(b.evaluate_pair(pairs[k],ROWS)["state"],pairs[k]["expected"])
        self.assertEqual(b.evaluate_pair(pairs["negated"],ROWS)["reason"],"unbound")
        self.assertEqual(b.evaluate_pair(pairs["wrong-revision"],ROWS)["reason"],"no-eligible")

    def test_no_scope_invention_and_bad_numbers(self):
        for t in ("Release p95 measured = 50 ms.",
                  "Release R7 p95 measured = 5e1 ms.",
                  "Release R7 p95 measured = 50 ms.\n",
                  "Release R7 p95 measured between 60 and 40 ms.",
                  "Release R7 p95 measured = 50 minutes."):
            self.assertIsNone(b.bind(t,"observation","en"))
        self.assertIsNone(b.bind("Release R7 p95 measured = 50 ms.","claim","en"))
        for t in (None,True,42,"x"*1025):
            self.assertIsNone(b.bind(t,"observation","en"))

    def test_substring_ablation_reproduces_unsafe_acceptance(self):
        r=ROWS["c-negated-en"]
        self.assertIsNone(b.bind(r["text"],r["kind"],r["language"]))
        self.assertIsNotNone(b.bind(r["text"],r["kind"],r["language"],relaxed=True))

    def test_archive_replay(self):
        result=b.report()
        self.assertEqual(result["records"],72)
        self.assertEqual(result["pairs"],13)
        self.assertEqual(result,json.loads((ARCHIVE/"result.json").read_bytes()))
        self.assertEqual(subprocess.check_output([sys.executable,"-B",b.__file__]),(ARCHIVE/"result.json").read_bytes())
        self.assertNotEqual(subprocess.run([sys.executable,"-B",b.__file__,"other.json"],capture_output=True).returncode,0)

    def test_exact_accepted_bindings_and_pair_counts(self):
        result=b.report()
        for condition,expected in (("full",10),("substring",9)):
            self.assertEqual(sum(p["actual"]==p["expected"] for p in result[condition]["pairs"].values()),expected)
            self.assertNotIn("wrong_binding",result[condition]["counts"]["all"])
        self.assertNotIn("unsafe_acceptance",result["full"]["counts"]["all"])
        self.assertEqual(result["substring"]["counts"]["all"]["unsafe_acceptance"],16)

    def test_archive_manifest(self):
        raw=(ARCHIVE/"SHA256SUMS").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"a469da274779b22a9cd6a06542778e757c8e8dea57d0c74356a8c36104e34880")
        entries=[line.split("  ",1) for line in raw.decode().splitlines()]
        self.assertEqual({name for _,name in entries},{"fixture.json","result.json"})
        self.assertEqual(len(entries),2)
        for digest,name in entries:
            self.assertEqual(hashlib.sha256((ARCHIVE/name).read_bytes()).hexdigest(),digest)
