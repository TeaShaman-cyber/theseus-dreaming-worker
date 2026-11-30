import unittest

from certificate_probe import report


class CertificateProbe(unittest.TestCase):
    def test_exact_frozen_controls(self):
        r=report()
        self.assertEqual(r["full_valuations"],270)
        self.assertEqual(r["partial_valuations"],832)
        self.assertEqual(r["snapshots"],6)
        self.assertEqual(r["full_reference_count"],23)
        self.assertEqual(r["smallest_reference_count"],11)
        self.assertEqual(r["snapshot_details"]["ash"]["certificates"],[["A","B","D"]])
        self.assertEqual(r["snapshot_details"]["birch"]["certificates"],[["D"]])
        self.assertEqual(r["snapshot_details"]["birch-changed"]["certificates"],[["A","B","C"]])
        self.assertEqual(r["snapshot_details"]["linden"]["certificates"],[["A"]])
        self.assertEqual(r["reuse"]["ash"]["unchanged_certificates"],[])
        self.assertEqual(r["reuse"]["birch"]["unchanged_certificates"],[])
        self.assertFalse(r["reuse"]["ash"]["same_decision"])
        self.assertTrue(r["reuse"]["birch"]["same_decision"])
        self.assertGreater(r["multiple_minimal_valuations"],0)
        self.assertGreater(r["unequal_minimal_size_valuations"],0)

    def test_equal_verdict_and_equal_reference_union_are_not_binding_identity(self):
        from copy import deepcopy
        from certificate_probe import reuse
        old = {
            "decision":"ALLOW", "states":{"A":"T","B":"T"},
            "certificates":[["A","B"]], "certificate_refs":[["E2","E3"]],
            "reference_hashes":{"E2":"a","E3":"b"},
            "premise_refs":{"A":["E2"],"B":["E3"]},
            "policy_identity":"fixed-policy",
        }
        self.assertEqual(reuse(old,deepcopy(old))["unchanged_certificates"],[["A","B"]])
        swapped = deepcopy(old)
        swapped["premise_refs"] = {"A":["E3"],"B":["E2"]}
        self.assertEqual(reuse(old,swapped)["unchanged_certificates"],[])
        changed = deepcopy(old)
        changed["reference_hashes"]["E2"] = "new-source"
        self.assertEqual(reuse(old,changed)["unchanged_certificates"],[])
        changed_policy = deepcopy(old)
        changed_policy["policy_identity"] = "changed-policy"
        self.assertEqual(reuse(old,changed_policy)["unchanged_certificates"],[])
