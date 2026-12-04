"""Fixed matched question protocol, no inference in tests."""
import json
from pathlib import Path
import sys
from unittest.mock import patch
import runpy
import unittest

folder=Path(__file__).resolve().parents[1]/"runs/20261204-native-packet-matched-qa"
sys.path.insert(0,str(folder))
import matched as m


class MatchedPacketTest(unittest.TestCase):
    def test_request_diff_is_only_evidence(self):
        a,b=[json.loads(m.wire(arm)) for arm in m.ARMS]
        self.assertEqual(a["messages"][0],b["messages"][0])
        x,y=[json.loads(v["messages"][1]["content"]) for v in (a,b)]
        self.assertEqual(x.pop("questions"),y.pop("questions"))
        self.assertNotEqual(x,y)
        a.pop("messages")
        b.pop("messages")
        self.assertEqual(a,b)
        self.assertNotIn("rubric",x)
        self.assertNotIn("rubric",y)

    def test_abstention_not_full_coverage(self):
        full=m.expected("expanded")
        compact=m.expected("compact")
        self.assertEqual(len(full),12)
        self.assertEqual(compact["q10"],"UNKNOWN")
        self.assertEqual(full["q10"],"OUTPUT_BUDGET_EXHAUSTED")
        answers={k:dict(value=v,reason="diagnostic") for k,v in compact.items()}
        result=m.score("compact",answers)
        self.assertEqual(result["correct"],12)
        self.assertEqual(result["useful_facts"],8)
        self.assertEqual(result["omitted_abstentions"],2)

    def test_strict_roster_and_reason(self):
        answers={k:dict(value=v,reason="diagnostic") for k,v in m.expected("compact").items()}
        self.assertEqual(m.parse(json.dumps(answers)),answers)
        answers.pop("q01")
        with self.assertRaises(ValueError):
            m.parse(json.dumps(answers))
        with self.assertRaises(ValueError):
            m.parse('{"q01":{},"q01":{}}')

    def test_incomplete_stream_not_accepted(self):
        for raw in (b'data: {}\n\n',b'data: {broken json}\n\n'):
            result=m.project("compact",raw,dict(http=200,exit=0,reason=None))
            self.assertNotEqual(result["outcome"],"COMPLETE")
            self.assertNotIn("answers",result)

    def test_historical_cli_cannot_dispatch(self):
        with patch.object(sys,"argv",[str(folder/"matched.py"),"run","compact"]), patch.object(m.j,"preflight",side_effect=AssertionError("unexpected dispatch preflight")):
            with self.assertRaises(SystemExit) as exc:
                runpy.run_path(str(folder/"matched.py"),run_name="__main__")
            self.assertIn("read-only",str(exc.exception))
