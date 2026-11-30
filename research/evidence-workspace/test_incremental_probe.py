import unittest
from incremental_probe import report


class IncrementalProbe(unittest.TestCase):
    def test_exact_work_and_full_rebuild_parity(self):
        r=report()
        self.assertEqual(r["initial_policies"],128)
        self.assertEqual(r["transitions"],16)
        self.assertEqual(r["mismatches"],0)
        self.assertEqual(r["events"][0]["evaluated"],128)
        self.assertEqual(r["events"][1]["evaluated"],0)
        self.assertEqual(r["events"][2]["evaluated"],4)
        self.assertEqual(r["events"][3]["evaluated"],0)
        self.assertEqual(r["events"][4]["evaluated"],4)
        self.assertEqual(r["events"][5]["evaluated"],4)
        self.assertEqual(r["events"][6]["evaluated"],4)
        self.assertEqual(r["events"][7]["evaluated"],1)
        self.assertEqual(r["events"][8]["evaluated"],0)
        self.assertEqual(r["events"][9]["evaluated"],1)
        self.assertEqual(r["events"][10]["evaluated"],128)
        self.assertEqual(r["events"][11]["evaluated"],0)
        self.assertEqual(r["events"][12]["evaluated"],128)
        self.assertEqual(r["events"][13]["evaluated"],128)
        self.assertEqual(r["events"][14]["evaluated"],128)
        self.assertEqual(r["events"][15]["evaluated"],4)
        self.assertLess(r["incremental_evaluated"],r["full_evaluated"])
        self.assertGreater(r["provenance_only_result_changes"],0)
