"""Protect the CPU runner's exact historical wheel closure."""
from pathlib import Path
import re
import unittest

ROOT=Path(__file__).resolve().parents[2]


class RuntimeLockTest(unittest.TestCase):
    def test_exact_pins_and_runner_hash_enforcement(self):
        lock=ROOT/"research/evidence-workspace/hindsight-cpu-requirements.txt"
        archived=ROOT/"research/runs/20261201-hindsight-decision/runtime.txt"
        def normalize(name):
            return re.sub(r"[-_.]+","-",name).lower()
        expected={normalize(k):v for k,v in (line.split("==") for line in archived.read_text().splitlines())}
        pins={}
        for line in lock.read_text().splitlines():
            if line.startswith("#"):
                continue
            match=re.fullmatch(r"([a-z0-9-]+)==([^ ]+) --hash=sha256:([a-f0-9]{64})",line)
            self.assertIsNotNone(match)
            name,version,_=match.groups()
            self.assertNotIn(name,pins)
            pins[name]=version
        self.assertEqual(pins,expected)
        workflow=(ROOT/".github/workflows/hindsight-decision-cpu.yml").read_text()
        commands=[line for line in workflow.splitlines() if "pip install" in line]
        self.assertEqual(len(commands),2)
        for command in commands:
            self.assertIn("--require-hashes",command)
        self.assertIn("hindsight-cpu-requirements.txt",commands[1])
