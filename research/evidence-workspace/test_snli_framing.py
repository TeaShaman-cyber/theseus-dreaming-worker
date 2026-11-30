import json
import unittest

from pilot import wire
from snli_framing import CASES, HEADER, roster, summarize, verify
from snli_transfer import roster as historical_roster
from test_relation_specialization import fake


class FramingTest(unittest.TestCase):
    def test_matched_inputs(self):
        requests=roster()
        self.assertEqual(len(requests),60)
        old={r["case"]:r["payload"]["messages"][1] for r in historical_roster()}
        for i in range(0,len(requests),2):
            pair={r["arm"]:r for r in requests[i:i+2]}
            a,b=(pair[k]["payload"] for k in ("original","guarded"))
            self.assertEqual(a["messages"][0],b["messages"][0])
            self.assertEqual(a["messages"][1],old[pair["original"]["case"]])
            full=json.loads(a["messages"][1]["content"])
            self.assertEqual(json.loads(b["messages"][1]["content"]),
                             {"premise":full["evidence"],"hypothesis":full["claim"]})
            self.assertEqual({k:v for k,v in a.items() if k!="messages"},
                             {k:v for k,v in b.items() if k!="messages"})

    def test_replay_and_abstention(self):
        gold={c["id"]:c["gold"] for c in CASES}
        rows=[fake(req,gold[req["case"]]) for req in roster()]
        header=dict(kind="header",**HEADER,source_sha="a"*40,run_id="12",run_attempt="1")
        def encode(rs):
            return b"\n".join(wire(r) for r in [header,*rs,dict(kind="summary",result=summarize(rs))])+b"\n"
        self.assertEqual(verify(encode(rows))["status"],"COMPLETE")
        self.assertEqual(summarize(rows)["matched"]["both_correct"],30)
        rows[-1]["raw"]="X"
        self.assertEqual(verify(encode(rows))["status"],"COMPLETE")
        self.assertEqual(summarize(rows)[rows[-1]["arm"]]["unresolved"],1)
        rows[-1]["raw"]="Y"
        self.assertEqual(verify(encode(rows))["status"],"PARTIAL")
