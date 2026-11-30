"""Regression tests for the reverse-trace validator's public diagnostics."""
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/reverse_trace"))
from reverse_trace_contract import validate_contract


class ReverseTraceContractTests(unittest.TestCase):
    def setUp(self):
        self.document = json.loads((ROOT / "contracts/dreaming-worker-invariants.json").read_text())
        self.document["invariants"] = self.document["invariants"][:1]

    def test_existing_contract_valid(self):
        self.assertEqual(validate_contract(self.document), [])

    def test_multi_field_diagnostic_order_and_duplicate_id(self):
        raw = self.document["invariants"][0]
        raw.update(title="", status="BAD", evidence=[{"kind": "bad", "ref": "", "supports": ""}],
                   watch_paths=["../outside", "src/*", "src/*"], watch_terms=["", "x", "x"],
                   proof_checks=[{"ref": "a", "contains_all": [""]}, {"ref": "a", "contains_all": []}])
        self.document["invariants"].append(copy.deepcopy(raw))
        prefix = "SCOPE-01 "
        errors = [
            prefix + "title must be non-empty string",
            prefix + "status must be one of ['DOCUMENTED', 'PARTIAL', 'STRONG']",
            prefix + "evidence[0] has invalid kind: 'bad'",
            prefix + "evidence[0] ref must be non-empty string",
            prefix + "evidence[0] supports must be non-empty string",
            prefix + "watch path must be safe relative pattern: '../outside'",
            prefix + "duplicate watch path: src/*",
            prefix + "watch term must be non-empty string: ''",
            prefix + "duplicate watch term: x",
            prefix + "proof_checks[0] contains_all term must be non-empty string: ''",
            prefix + "duplicate proof check ref: a",
            prefix + "proof_checks[1] contains_all must be non-empty list",
        ]
        self.assertEqual(validate_contract(self.document), errors + ["duplicate invariant id: SCOPE-01"] + errors)

    def test_unhashable_status_and_kind_report_invalid_contract(self):
        raw = self.document["invariants"][0]
        raw["status"] = []
        raw["evidence"][0]["kind"] = {}
        self.assertEqual(validate_contract(self.document), [
            "SCOPE-01 status must be one of ['DOCUMENTED', 'PARTIAL', 'STRONG']",
            "SCOPE-01 evidence[0] has invalid kind: {}",
        ])
