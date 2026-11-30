import hashlib
import json
from pathlib import Path
import unittest

from incremental_probe import report


class IncrementalArchive(unittest.TestCase):
    def test_exact_frozen_result_and_replay(self):
        archive=Path(__file__).resolve().parents[1]/"runs/20261130-incremental-certificates"
        data=(archive/"result.json").read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         "030a720df2f57b9f9da8f223d70647f2d0934df62f3f9427aea21a4e2d21da6b")
        self.assertEqual(json.loads(data),report())
