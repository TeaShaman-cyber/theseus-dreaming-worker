import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/quality"))
from sonar_export import build

class SonarExportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        p = self.root / "src/example.ts"
        p.parent.mkdir()
        p.write_text("function f() {\n  return 1;\n}\n")
        self.sha = "a" * 40
        self.coverage = json.dumps({str(p): {"path": str(p)}}).encode()
        self.lcov = f"TN:\nSF:{p}\nDA:1,1\nDA:2,0\nLF:2\nLH:1\nend_of_record\n"
        self.report = dict(schema="theseus.dw.crap-report.v1", sourceCommit=self.sha,
                           mode="combined", disposition="ADVISORY", files=["src/example.ts"],
                           coverageSha256=hashlib.sha256(self.coverage).hexdigest(),
                           total=3, above30=1, unknown=1, methods=[
                               dict(file="src/example.ts", name="f", start=1, end=3, complexity=6,
                                    coverage=0, coverageKind="stmt", coverageStatus="measured", crap=42),
                               dict(file="src/example.ts", name="g", start=2, end=2, complexity=2,
                                    coverage=100, coverageKind="branch", coverageStatus="measured", crap=2),
                               dict(file="src/example.ts", name="h", start=3, end=3, complexity=99,
                                    coverage=None, coverageStatus="unknown", crap=None)])
    def export(self):
        return build(self.root, {"src/example.ts"}, self.sha, self.coverage, self.lcov, self.report)
    def test_normalized_lcov_and_only_measured_hotspot(self):
        lcov, external = self.export()
        self.assertIn("SF:src/example.ts\n", lcov)
        self.assertNotIn(str(self.root), lcov)
        self.assertEqual(len(external["issues"]), 1)
        self.assertEqual(external["issues"][0]["primaryLocation"]["textRange"], {"startLine":1,"endLine":3})
        self.assertEqual(external["rules"][0]["impacts"], [{"softwareQuality":"MAINTAINABILITY","severity":"INFO"}])
    def test_reject_wrong_source_or_missing_coverage(self):
        self.report["sourceCommit"] = "b"*40
        with self.assertRaises(ValueError): self.export()
        self.report["sourceCommit"] = self.sha
        self.lcov = ""
        with self.assertRaises(ValueError): self.export()
    def test_reject_wrong_digest_and_invalid_path(self):
        self.report["coverageSha256"] = "0"*64
        with self.assertRaises(ValueError): self.export()
        self.report["coverageSha256"] = hashlib.sha256(self.coverage).hexdigest()
        self.lcov = self.lcov.replace(str(self.root/"src/example.ts"), "../src/example.ts")
        with self.assertRaises(ValueError): self.export()
    def test_reject_false_crap_and_unmeasured_finding(self):
        self.report["methods"][0]["crap"] = 99
        with self.assertRaises(ValueError): self.export()
        self.report["methods"][0]["crap"] = 42
        self.report["methods"][2]["crap"] = 99
        with self.assertRaises(ValueError): self.export()
    def test_reject_outside_line_and_duplicate_record(self):
        self.report["methods"][0]["end"] = 99
        with self.assertRaises(ValueError): self.export()
        self.report["methods"][0]["end"] = 3
        self.lcov += self.lcov
        with self.assertRaises(ValueError): self.export()
