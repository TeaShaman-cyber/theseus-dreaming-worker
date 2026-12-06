"""Check that graph QA accepts only implementation links to tracked snapshot files."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class GraphLinkTests(unittest.TestCase):
    def run_graph(self, mutate):
        with tempfile.TemporaryDirectory(prefix="dw-graph-link-test-") as directory:
            root = Path(directory)
            workspace = root / "repo"
            workspace.mkdir()
            outside = root / "outside.ts"
            outside.write_text("synthetic witness\n")
            tracked = subprocess.check_output(
                ["git", "ls-files", "-z", "--", "src", "specs", "infra",
                 ".specd/metadata", "specd.yaml"], cwd=ROOT,
            ).decode().split("\0")
            for name in filter(None, tracked):
                target = workspace / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / name, target)
            (workspace / "tools/specd").mkdir(parents=True)
            shutil.copy2(ROOT / "tools/specd/check-graph.py", workspace / "tools/specd")
            (workspace / "tools/specd/node_modules").symlink_to(
                ROOT / "tools/specd/node_modules", target_is_directory=True)
            subprocess.run(["git", "init", "-q"], cwd=workspace, check=True)
            subprocess.run(["git", "add", "src", "specs", "infra",
                            ".specd/metadata", "specd.yaml"], cwd=workspace, check=True)
            mutate(workspace, outside)
            result = subprocess.run(
                ["python3", "-B", "tools/specd/check-graph.py"], cwd=workspace,
                capture_output=True, text=True, timeout=90,
            )
            return result

    def test_outside_file_with_no_symbols_cannot_pass_graph_gate(self):
        def mutate(workspace, outside):
            lock = workspace / "specs/intake/session-search-boundary/spec-lock.json"
            data = json.loads(lock.read_text())
            data["implementation"].append({"file": f"default:{outside}", "symbols": []})
            lock.write_text(json.dumps(data))
        result = self.run_graph(mutate)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("legacy implementation file missing", result.stderr)

    def test_native_graph_positive_snapshot(self):
        result = self.run_graph(lambda workspace, outside: None)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(result.stdout, r"SPECD_GRAPH_PASS files=\d+ symbols=\d+ specs=11 calls=\d+ dependencies=\d+ linkedSymbols=\d+ storageContext=\d+")

    def test_legacy_dependency_mismatch_rejected(self):
        def mutate(workspace, outside):
            lock = workspace / "specs/ledger/postgres-storage/spec-lock.json"
            data = json.loads(lock.read_text())
            data["dependsOn"].append("default:missing-spec")
            lock.write_text(json.dumps(data))
        result = self.run_graph(mutate)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("legacy dependency mapping disagrees", result.stderr)

    def test_nonexistent_symbol_rejected(self):
        def mutate(workspace, outside):
            lock = workspace / "specs/intake/session-search-boundary/spec-lock.json"
            data = json.loads(lock.read_text())
            data["implementation"][0]["symbols"].append("syntheticNonexistentGraphWitness141")
            lock.write_text(json.dumps(data))
        result = self.run_graph(mutate)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertIn("native graph cannot resolve linked symbol", result.stderr)
