import hashlib
import json
from pathlib import Path
import unittest

from frontier_probe import report


class FrontierArchive(unittest.TestCase):
    def test_exact_frozen_result_and_replay(self):
        archive = Path(__file__).resolve().parents[1] / "runs/20261130-graph-frontier"
        data = (archive / "result.json").read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         "7661c2eb5ada15153a5344d05b1ee8682a7af1f40c0e769e8a45b9948bfc40c3")
        self.assertEqual(json.loads(data), report())
