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


class ProofMatrixTests(unittest.TestCase):
    def setUp(self):
        self.document = json.loads((ROOT / "contracts/dreaming-worker-invariants.json").read_text())
        self.document["invariants"] = self.document["invariants"][:1]
        self.raw = self.document["invariants"][0]
        self.raw.update(
            watch_paths=["src/*", "test/*"],
            watch_terms=["anchor"],
            evidence=[
                {"kind": "test", "ref": "test/a", "supports": "test"},
                {"kind": "code", "ref": "src/a", "supports": "implementation"},
                {"kind": "historical", "ref": "history", "supports": "context"},
            ],
            proof_checks=[{"ref": "src/a", "contains_all": ["anchor"]}],
        )
        self.files = {"src/a": "anchor", "test/a": "anchor"}

    def matrix(self, patches):
        from reverse_trace_contract import build_proof_matrix
        rows = build_proof_matrix(self.document, patches, self.files)
        self.assertEqual(len(rows), 1)
        return rows[0]

    def test_all_review_states_and_precedence(self):
        self.assertEqual(self.matrix({"src/other": "anchor"})["review_state"],
                         "IMPACT_WITHOUT_DECLARED_EVIDENCE_CHANGE")
        row = self.matrix({"src/a": "ANCHOR"})
        self.assertEqual(row["review_state"], "IMPLEMENTATION_CHANGED_TEST_EVIDENCE_UNCHANGED")
        self.assertEqual(row["declared_evidence_refs"], ["history", "src/a", "test/a"])
        self.assertEqual(row["unchanged_test_evidence_refs"], ["test/a"])
        self.assertEqual(row["matched_terms"], ["anchor"])
        self.assertEqual(self.matrix({"src/a": "anchor", "test/a": "anchor"})["review_state"],
                         "EVIDENCE_CHANGED_RECHECK_SEMANTICS")
        self.files.pop("test/a")
        self.assertEqual(self.matrix({"src/a": "anchor"})["review_state"],
                         "DECLARED_EVIDENCE_MISSING")
        self.files["src/a"] = ""
        row = self.matrix({"src/a": "anchor"})
        self.assertEqual(row["review_state"], "DECLARED_WITNESS_MISSING")
        self.assertEqual(row["missing_witness_terms"], {"src/a": ["anchor"]})
        self.assertEqual(row["missing_evidence_refs"], ["test/a"])
        self.raw.pop("proof_checks")
        self.assertEqual(self.matrix({"src/a": "anchor"})["review_state"],
                         "DECLARED_EVIDENCE_MISSING")
        self.files["test/a"] = "anchor"
        self.assertEqual(self.matrix({"src/a": "anchor"})["review_state"],
                         "SEMANTIC_REVIEW_REQUIRED")

    def test_missing_ref_is_not_missing_term(self):
        from reverse_trace_contract import evaluate_proof_witnesses
        self.files.pop("src/a")
        row = evaluate_proof_witnesses(self.document, self.files)[0]
        self.assertEqual(row["missing_refs"], ["src/a"])
        self.assertEqual(row["missing_terms"], {})
        self.assertEqual(row["witness_status"], "DECLARED_WITNESS_MISSING")
