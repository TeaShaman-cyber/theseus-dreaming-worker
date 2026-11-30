import unittest
from frontier_probe import measure

class DiamondProbe(unittest.TestCase):
    def test_exact_paths_and_compact_closure(self):
        r=measure(4,materialize=True)
        self.assertEqual((r["nodes"],r["edges"],r["paths"]),(13,16,16))
        self.assertTrue(r["exact_path_parity"])
        self.assertLess(r["closure_bytes"],r["path_packet_bytes"])

    def test_count_only_bound(self):
        r=measure(16,materialize=False)
        self.assertEqual((r["nodes"],r["edges"],r["paths"]),(49,64,65536))
        self.assertIsNone(r["path_packet_bytes"])
        self.assertIsNone(r["exact_path_parity"])
        with self.assertRaises(ValueError):
            measure(16,materialize=True)
