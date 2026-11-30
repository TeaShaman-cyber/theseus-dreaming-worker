import hashlib
import json
from pathlib import Path
import unittest

from dependent_probe import report


class DependentArchive(unittest.TestCase):
    def test_exact_frozen_result_and_replay(self):
        archive=Path(__file__).resolve().parents[1]/"runs/20261201-dependent-hypotheses"
        data=(archive/"result.json").read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         "52815aaa272af9676f5ce4f6e88743c6e2f24a7200e30fc3f9caadd99c26d56b")
        self.assertEqual(json.loads(data),report())
