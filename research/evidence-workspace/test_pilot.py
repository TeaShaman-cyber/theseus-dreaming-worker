import unittest
from fixtures import CASES
from pilot import trial, simulate, replay, summarize, validate_attempt, request_payload, HEADER
from workspace import Workspace, wire
import hashlib

class ProtocolTest(unittest.TestCase):
    def row(self, req, reply, **extra):
        return dict(kind="attempt", case=req["case"],arm=req["arm"],step=req["step"],
                    wire_sha=hashlib.sha256(wire(req["payload"])).hexdigest(),
                    status=200,model=HEADER["model"],finish="stop",raw=reply,
                    prompt_tokens=100,output_tokens=2,total_tokens=102,
                    preflight_tokens=100,latency_ms=1,error=None,**extra)
    def test_adaptive_lookup_and_counterevidence(self):
        c=CASES[1]
        r,rows=trial(c,"adaptive",lambda req:self.row(req,"A" if req["step"]==0 else "U"))
        self.assertEqual(r["guarded"],"DEFER")
        self.assertEqual(r["lookups"],["A"])
        self.assertEqual(r["calls"],2)
        self.assertEqual(r["total_tokens"],204)
        self.assertEqual(replay(c,"adaptive",rows),r)
    def test_early_allow_is_not_accepted(self):
        r,_=trial(CASES[1],"adaptive",lambda req:self.row(req,"Y"))
        self.assertEqual(r["provisional"],"ALLOW")
        self.assertIsNone(r["guarded"])
        self.assertTrue(r["false_allow"])
        self.assertTrue(r["unsupported_allow"])
    def test_early_denial_with_complete_failed_atom(self):
        r,_=trial(CASES[-1],"adaptive",lambda req:self.row(req,"N"))
        self.assertEqual(r["guarded"],"DENIED")
        self.assertEqual(r["lookups"],[])
        self.assertEqual(r["omitted"],["A","C"])
    def test_repeat_wrong_arm_and_budget(self):
        r,rows=trial(CASES[1],"adaptive",lambda req:self.row(req,"A"))
        self.assertEqual(r["status"],"QUERY_REJECTED")
        self.assertEqual(r["calls"],2)
        self.assertEqual(r["lookups"],["A"])
        with self.assertRaises(ValueError):replay(CASES[1],"adaptive",rows+[rows[-1]])
        r,_=trial(CASES[0],"full",lambda req:self.row(req,"A"))
        self.assertEqual(r["status"],"QUERY_REJECTED")
        r,_=trial(CASES[4],"adaptive",lambda req:self.row(req,"ABCY"[req["step"]]))
        self.assertEqual(r["calls"],4)
        self.assertEqual(r["lookups"],["A","B","C"])
        self.assertEqual(r["guarded"],"ALLOW")
    def test_receipt_identity_and_failure(self):
        with Workspace(CASES[0]) as db:
            req=request_payload(CASES[0],"full",0,db.full(),[],db)
            row=self.row(req,"Y")
            validate_attempt(req,row)
            for bad in [{"prompt_tokens":True},{"total_tokens":103},{"wire_sha":"0"*64},
                        {"output_tokens":9,"total_tokens":109},{"preflight_tokens":99},
                        {"latency_ms":-1},{"step":False}]:
                with self.subTest(bad=bad),self.assertRaises(ValueError):
                    validate_attempt(req,{**row,**bad})
        r,rows=trial(CASES[0],"scoped",lambda req:{**self.row(req,None),"status":400,"model":None,
            "finish":None,"prompt_tokens":None,"output_tokens":None,"total_tokens":None,
            "error":"HTTP_ERROR"})
        self.assertEqual(r["status"],"TRANSPORT_BLOCKED")
        self.assertIsNone(r["guarded"])
        self.assertIsNone(r["total_tokens"])
        self.assertEqual(replay(CASES[0],"scoped",rows),r)
    def test_simulated_complete_baseline_not_model_evidence(self):
        r=simulate()
        self.assertEqual(r["complete_cells"],18)
        for arm in ("full","scoped","adaptive"):
            self.assertEqual(r["arms"][arm]["guarded_correct"],6)
        self.assertEqual(r["arms"]["adaptive"]["lookups"],3)
        self.assertEqual(r["arms"]["adaptive"]["calls"],9)
        self.assertEqual(r["arms"]["adaptive"]["total_tokens"],None)

if __name__=="__main__":unittest.main()

class ReceiptTest(unittest.TestCase):
    def test_exact_roster_summary_and_partial(self):
        from pilot import roster, verify_receipt
        from workspace import decision
        h=dict(kind="header",**HEADER,source_sha="a"*40,run_id="12",run_attempt="1")
        results=[];rows=[]
        for c,arm in roster():
            def choose(req):
                packet=__import__("json").loads(req["payload"]["messages"][1]["content"])
                with Workspace(c) as db:
                    visible=packet["rows"]
                    v,_=decision(db.visible_eligible(visible),db.counts())
                    letter={"ALLOW":"Y","DENIED":"N","DEFER":"U"}[v] if v else db.omitted(visible)[0]
                return ProtocolTest().row(req,letter)
            result,attempts=trial(c,arm,choose)
            results.append(result);rows+=attempts
        terminal=dict(kind="summary",result=summarize(results))
        def encode(items):return b"\n".join(wire(r) for r in items)+b"\n"
        self.assertEqual(verify_receipt(encode([h,*rows,terminal]))["status"],"COMPLETE")
        self.assertEqual(verify_receipt(encode([h,*rows]))["status"],"PARTIAL")
        self.assertEqual(verify_receipt(encode([h,rows[0]]))["status"],"PARTIAL")
        for forged in ({**h,"max_calls":37},{**h,"duckdb":"1.0"},{**h,"source_sha":True}):
            with self.assertRaises(ValueError):verify_receipt(encode([forged,*rows,terminal]))
        with self.assertRaises(ValueError):verify_receipt(encode([h,rows[1],rows[0],*rows[2:],terminal]))
        with self.assertRaises(ValueError):verify_receipt(encode([h,*rows,{**terminal,"result":{**terminal["result"],"complete_cells":17}}]))
        with self.assertRaises(ValueError):verify_receipt(b'{"kind":"header","kind":"header"}\n')
