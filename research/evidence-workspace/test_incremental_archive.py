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

    def test_exact_timing_receipt(self):
        import statistics
        archive=Path(__file__).resolve().parents[1]/"runs/20261130-incremental-certificates"
        data=(archive/"timing.json").read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(),
                         "79c0befa4c552c0c1d2631c104a393e843093a7ae7dcef805fa25fcc47f5a2c0")
        r=json.loads(data)
        self.assertEqual(r["source_sha"],"2ff26f2c330b8d3655b3e39c6e5ab0d0856531b3")
        self.assertEqual(len(r["orders"]),6)
        for arm,samples in r["samples_ns"].items():
            self.assertEqual(len(samples),6)
            self.assertTrue(all(type(v) is int and v>0 for v in samples))
            self.assertEqual(r["median_ns"][arm],statistics.median(samples))
