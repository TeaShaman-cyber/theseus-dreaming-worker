"""Verify retained hosted CPU evidence without downloading a model."""
import hashlib
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "research/runs/20261130-openrca-comprehension-cpu"
MANIFEST_SHA = "983775cf48a89244e03dd1410c4a9b58927db25dd7612741632e91f9baa18bfc"


class OpenRCACPUReceipt(unittest.TestCase):
    def test_exact_frozen_archive_and_replay(self):
        manifest = (ARCHIVE / "SHA256SUMS").read_bytes()
        self.assertEqual(hashlib.sha256(manifest).hexdigest(), MANIFEST_SHA)
        subprocess.run(["sha256sum", "-c", "SHA256SUMS"], cwd=ARCHIVE,
                       check=True, capture_output=True, timeout=30)
        actual = subprocess.check_output([
            sys.executable, "-B", str(ROOT / "research/openrca/run_cpu_comprehension.py"),
            "--verify"
        ], input=(ARCHIVE / "receipt.jsonl").read_bytes(), timeout=30)
        self.assertEqual(actual, (ARCHIVE / "summary.json").read_bytes())
