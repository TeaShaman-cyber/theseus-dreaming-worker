import unittest
from insufficient import CASES, HEADER, roster, summarize, verify, eligible
from pilot import wire, sha

def fake(req, raw):
    return dict(kind="attempt",case=req["case"],arm=req["arm"],step=0,
        wire_sha=sha(wire(req["payload"])),status=200,model=HEADER["model"],
        finish="stop",raw=raw,prompt_tokens=100,output_tokens=2,total_tokens=102,
        preflight_tokens=100,latency_ms=1,error=None)

def perfect():
    gold={c["id"]:c["gold"] for c in CASES}
    return [fake(r,gold[r["case"]]) for r in roster()]

def receipt(rows):
    h=dict(kind="header",**HEADER,source_sha="a"*40,run_id="12",run_attempt="1")
    return b"\n".join(wire(r) for r in [h,*rows,dict(kind="summary",result=summarize(rows))])+b"\n"

class InsufficientTest(unittest.TestCase):
    def test_fixed_roster_and_perfect_predictions(self):
        self.assertEqual(len(roster()),22)
        self.assertEqual(sum(not eligible(c) for c in CASES),2)
        for r in roster():
            self.assertNotIn("gold",r["payload"]["messages"][1]["content"])
        result=summarize(perfect())
        self.assertEqual(result["original"]["correct"],12)
        self.assertEqual(result["guarded"]["correct"],12)
        self.assertEqual(result["guarded"]["calls"],10)
        self.assertEqual(result["guarded"]["total_tokens"],1020)
        self.assertEqual(result["matched"]["guarded_correct"],10)
        self.assertEqual(result["guarded"]["contradiction_recall_count"],3)

    def test_false_nonneutral_and_abstention_are_distinct(self):
        rows=perfect()
        neutral=next(c["id"] for c in CASES if eligible(c) and c["gold"]=="N")
        r=next(r for r in rows if r["case"]==neutral and r["arm"]=="guarded")
        r["raw"]="S"
        self.assertEqual(summarize(rows)["guarded"]["false_nonneutral"],1)
        r["raw"]="X"
        s=summarize(rows)["guarded"]
        self.assertEqual((s["false_nonneutral"],s["unresolved"],s["correct"]),(0,1,11))
        self.assertEqual(verify(receipt(rows))["status"],"COMPLETE")
        r["raw"]="Y"
        self.assertEqual(verify(receipt(rows))["status"],"PARTIAL")

    def test_partial_and_corrupt_receipt(self):
        rows=perfect()
        self.assertEqual(verify(receipt(rows[:2]))["status"],"PARTIAL")
        self.assertEqual(verify(receipt(rows))["status"],"COMPLETE")
        rows[0]["wire_sha"]="0"*64
        with self.assertRaises(ValueError):verify(receipt(rows))
        rows=perfect()
        rows[0]["error"]="ACCOUNTING"
        rows[0]["prompt_tokens"]=rows[0]["output_tokens"]=rows[0]["total_tokens"]=None
        self.assertIsNone(summarize(rows[:1])[rows[0]["arm"]]["total_tokens"])
        with self.assertRaises(ValueError):verify(receipt(rows))

    def test_protocol_replay_independent_of_base_transport_changes(self):
        from unittest.mock import patch
        import pilot
        rows=perfect()
        with patch.dict(pilot.HEADER,{"model":"other-model"}), patch.object(pilot,"MAX_PROMPT",1), patch.object(pilot,"MAX_OUTPUT",1):
            self.assertEqual(verify(receipt(rows))["status"],"COMPLETE")
        bad=[dict(rows[0],prompt_tokens=4097,preflight_tokens=4097,total_tokens=4099)]
        with patch.object(pilot,"MAX_PROMPT",8192):
            with self.assertRaises(ValueError):
                verify(receipt(bad))
