"""Archived auditors accept no caller-controlled filesystem paths."""
from pathlib import Path
import subprocess
import sys
import unittest

ARCHIVE = Path(__file__).resolve().parents[1] / "runs/20261202-tdecision"


class AuditCliTest(unittest.TestCase):
    def test_fixed_archive_replay(self):
        for script, expected in (("independent.py", "audit.json"),
                                 ("retrieval_selection_audit.py", "retrieval-selection-audit.json")):
            with self.subTest(script=script):
                result = subprocess.check_output([sys.executable, "-B", str(ARCHIVE / script)])
                self.assertEqual(result, (ARCHIVE / expected).read_bytes())

    def test_caller_paths_rejected(self):
        for script in ("independent.py", "retrieval_selection_audit.py"):
            with self.subTest(script=script):
                result = subprocess.run([sys.executable, "-B", str(ARCHIVE / script),
                                         "receipt.jsonl", "attempts.jsonl"],
                                        capture_output=True, check=False)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, b"")
                self.assertIn(b"does not accept arguments", result.stderr)
