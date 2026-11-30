import unittest
from relation_specialization import CASES, HEADER, roster, summarize, verify, baseline
from pilot import wire, sha

def fake(req, raw):
    return dict(kind="attempt",case=req["case"],arm=req["arm"],step=req["step"],
        wire_sha=sha(wire(req["payload"])),status=200,model=HEADER["model"],
        finish="stop",raw=raw,prompt_tokens=100,output_tokens=2,total_tokens=102,
        preflight_tokens=100,latency_ms=1,error=None)

def perfect():
    gold={c["id"]:c["gold"] for c in CASES}
    return [fake(r,gold[r["case"]] if r["arm"]=="unified" else
        "Y" if gold[r["case"]]=={"support":"S","contradiction":"C"}[r["arm"]] else "N")
        for r in roster()]

class RelationTest(unittest.TestCase):
    def test_roster_and_perfect_predictions(self):
        requests=roster()
        self.assertEqual(len(requests),36)
        for req in requests:
            self.assertNotIn("gold",req["payload"]["messages"][1]["content"])
        r=summarize(perfect())
        self.assertEqual(r["unified"]["correct"],12)
        self.assertEqual(r["split"]["correct"],12)
        self.assertEqual(r["split"]["calls"],24)
        self.assertEqual(r["split"]["total_tokens"],2448)
        self.assertEqual(r["split"]["contradiction_recall_count"],4)
        self.assertEqual(baseline()["correct"],2)
    def test_conflict_and_abstention_not_neutral(self):
        rows=perfect()
        for row in rows:
            if row["case"]==CASES[0]["id"] and row["arm"]!="unified":
                row["raw"]="Y"
        r=summarize(rows)
        self.assertEqual(r["split"]["conflicts"],1)
        self.assertEqual(r["split"]["correct"],11)
        rows[0]["raw"]="X"
        self.assertEqual(summarize(rows)["unified"]["unresolved"],1)
    def test_replay_and_partial_accounting(self):
        h=dict(kind="header",**HEADER,source_sha="a"*40,run_id="12",run_attempt="1")
        rows=perfect()
        encode=lambda rs:b"\n".join(wire(r) for r in rs)+b"\n"
        self.assertEqual(verify(encode([h,*rows,dict(kind="summary",result=summarize(rows))]))["status"],"COMPLETE")
        self.assertEqual(verify(encode([h,*rows[:2]]))["status"],"PARTIAL")
        bad=dict(rows[0],wire_sha="0"*64)
        with self.assertRaises(ValueError):verify(encode([h,bad]))
        bad=dict(rows[0],prompt_tokens=None,output_tokens=None,total_tokens=None,error="ACCOUNTING")
        partial=verify(encode([h,bad,dict(kind="summary",result=summarize([bad]))]))
        self.assertEqual(partial["status"],"PARTIAL")
        self.assertIsNone(partial["result"]["unified"]["total_tokens"])
        with self.assertRaises(ValueError):verify(encode([h,bad,rows[1]]))

    def test_completion_requires_valid_output_but_allows_abstention(self):
        h=dict(kind="header",**HEADER,source_sha="a"*40,run_id="12",run_attempt="1")
        for raw,finish,status in (("X","stop","COMPLETE"),("Y","stop","PARTIAL"),("S","length","PARTIAL")):
            rows=perfect()
            rows[-3 if rows[-3]["arm"]=="unified" else -2 if rows[-2]["arm"]=="unified" else -1]["raw"]=raw
            row=next(r for r in rows[-3:] if r["arm"]=="unified")
            row["finish"]=finish
            data=b"\n".join(wire(r) for r in [h,*rows,dict(kind="summary",result=summarize(rows))])+b"\n"
            self.assertEqual(verify(data)["status"],status)

    def test_header_does_not_inherit_changed_workspace_settings(self):
        import importlib
        from unittest.mock import patch
        import pilot
        import relation_specialization as rel
        frozen=dict(rel.HEADER)
        with patch.dict(pilot.HEADER,{"runtime":"changed-runtime"}):
            try:
                self.assertEqual(importlib.reload(rel).HEADER,frozen)
            finally:
                pass
        importlib.reload(rel)

    def test_frozen_protocol_limits_and_model_are_independent(self):
        from unittest.mock import patch
        import pilot
        rows=perfect()
        h=dict(kind="header",**HEADER,source_sha="a"*40,run_id="12",run_attempt="1")
        def encode(rs):
            return b"\n".join(wire(r) for r in [h,*rs,dict(kind="summary",result=summarize(rs))])+b"\n"
        data=encode(rows)
        with patch.dict(pilot.HEADER,{"model":"other-model"}), patch.object(pilot,"MAX_PROMPT",1), patch.object(pilot,"MAX_OUTPUT",1):
            self.assertEqual(verify(data)["status"],"COMPLETE")
        for p,o in ((4097,2),(100,9)):
            bad=[dict(rows[0],prompt_tokens=p,preflight_tokens=p,output_tokens=o,total_tokens=p+o)]
            with patch.object(pilot,"MAX_PROMPT",8192),patch.object(pilot,"MAX_OUTPUT",32):
                with self.assertRaises(ValueError):
                    verify(encode(bad))
