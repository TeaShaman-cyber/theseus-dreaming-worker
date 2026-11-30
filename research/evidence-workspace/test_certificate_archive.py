import hashlib
import json
from pathlib import Path
import unittest

from certificate_probe import report


class CertificateArchive(unittest.TestCase):
    def test_exact_frozen_result_and_replay(self):
        archive = Path(__file__).resolve().parents[1] / "runs/20261130-minimal-certificates"
        data = (archive / "result.json").read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         "22508537a04fe45ae30d854e80ee446397a8ed17049f71c9fba324a8b0ea8467")
        self.assertEqual(json.loads(data), report())
