"""Offline OpenRCA regression and archive replay in the canonical QA suite."""
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "research/openrca"
RUNS = ROOT / "research/runs"
METRIC = RUNS / "20261129-openrca-telecom"
TRACE = RUNS / "20261129-openrca-trace"
BUDGET = RUNS / "20261129-openrca-budget"
TOKEN = RUNS / "20261129-openrca-token"


class OpenRCAResearch(unittest.TestCase):
    def run_python(self, *args, cwd=ROOT):
        return subprocess.check_output(
            [sys.executable, "-B", *map(str, args)], cwd=cwd, timeout=30
        )

    def test_research_regressions(self):
        self.run_python("-m", "unittest", "discover", "-p", "test_*.py", cwd=RESEARCH)

    def test_archived_hashes_and_aggregates(self):
        for directory in (METRIC, TRACE, BUDGET, TOKEN):
            with self.subTest(archive=directory.name):
                subprocess.run(["sha256sum", "-c", "SHA256SUMS"],
                               cwd=directory, check=True, capture_output=True, timeout=30)
        self.run_python(METRIC / "verify.py")
        for verifier, directory, inputs in (
            ("verify_trace.py", TRACE, (METRIC,)),
            ("verify_budget.py", BUDGET, (TRACE, METRIC)),
            ("verify_token.py", TOKEN, (BUDGET,)),
        ):
            with self.subTest(verifier=verifier):
                actual = self.run_python(RESEARCH / verifier, directory, *inputs)
                self.assertEqual(actual, (directory / "aggregate.json").read_bytes())
