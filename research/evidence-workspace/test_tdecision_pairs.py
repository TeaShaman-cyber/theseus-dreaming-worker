import copy
import math
import unittest

import tdecision_pairs as t


class PairSelectionTest(unittest.TestCase):
    def row(self):
        packet=next(p for p in t.roster() if len(p["ids"])>=2)
        options=t.options(packet)
        keys=list(options)
        ids=list(range(100,100+len(keys)))
        probs=[.4]+[.6/(len(keys)-1)]*(len(keys)-1)
        raw=[(math.log(.5*p),i) for p,i in zip(probs,ids)]
        prompt=[4,5,6]
        row=dict(t.identity(packet),kind="model",request_sha=t.request_sha(packet),
                 prompt_ids=prompt,prompt_sha=t.digest(t.wire(prompt)),label_ids=ids,vocab=1000,
                 attempts=[dict(n_probs=256,tokens_evaluated=3,tokens_predicted=1,
                                scores=raw,latency_ns=4)],
                 answer=dict(type="choice",choice=keys[0],probabilities=dict(zip(keys,probs)),
                             confidence=(len(keys)*.4-1)/(len(keys)-1),x_label_mass=.5))
        return packet,row

    def test_exact_frozen_roster(self):
        packets=t.roster()
        self.assertEqual(len(packets),51)
        self.assertEqual(len({(p["query"],p["arm"]) for p in packets}),51)
        self.assertEqual(sum(len(p["ids"])<2 for p in packets),8)
        self.assertEqual(t.header()["max_physical_calls"],86)
        self.assertEqual(t.header()["max_questions"],43)
        self.assertEqual(sum(t.complete(p) for p in packets),16)
        self.assertEqual(sum(p["query"]=="absent" for p in packets),3)

    def test_request_excludes_gold_and_enumerates_pairs(self):
        for p in t.roster():
            n=len(p["ids"])
            if n<2:
                with self.assertRaises(ValueError):
                    t.request(p)
                continue
            req=t.request(p)
            self.assertEqual(len(t.options(p)),n*(n-1)//2+1)
            self.assertEqual(list(t.options(p))[-1],"DEFER")
            changed=dict(p,gold=["impossible"],prior="wrong_selection")
            self.assertEqual(req,t.request(changed))
            self.assertEqual(t.request_sha(p),t.request_sha(changed))

    def test_deterministic_bypass_and_incomplete_selection(self):
        p=next(p for p in t.roster() if len(p["ids"])<2)
        row=t.deferred_row(p)
        self.assertEqual(t.validate_row(p,row),"DEFER")
        with self.assertRaises(ValueError):
            t.validate_row(p,dict(row,attempts=[]))
        incomplete=next(p for p in t.roster() if len(p["ids"])>=2 and not t.complete(p))
        self.assertEqual(t.outcome(incomplete,next(iter(t.options(incomplete)))),"wrong_selection")
        self.assertEqual(t.outcome(incomplete,"DEFER"),"deferred_incomplete")
        complete=next(p for p in t.roster() if t.complete(p))
        self.assertEqual(t.outcome(complete,"DEFER"),"missed_available")
        key=next(k for k in t.options(complete) if t.selected(complete,k)==set(complete["gold"]))
        self.assertEqual(t.outcome(complete,key),"grounded")

    def test_receipt_identity_distribution_and_retry(self):
        p,row=self.row()
        self.assertEqual(t.validate_row(p,row),row["answer"]["choice"])
        for bad in (dict(row,request_sha="0"*64),dict(row,label_ids=[100]*len(row["label_ids"])),
                    dict(row,prompt_sha="0"*64)):
            with self.assertRaises(ValueError):
                t.validate_row(p,bad)
        bad=copy.deepcopy(row)
        bad["answer"]["probabilities"][bad["answer"]["choice"]]=.9
        with self.assertRaises(ValueError):
            t.validate_row(p,bad)
        first=copy.deepcopy(row["attempts"][0])
        first["scores"].pop()
        second=dict(row["attempts"][0],n_probs=1000)
        self.assertEqual(t.validate_row(p,dict(row,attempts=[first,second])),row["answer"]["choice"])
        with self.assertRaises(ValueError):
            t.validate_row(p,dict(row,attempts=[row["attempts"][0],second]))
        with self.assertRaises(ValueError):
            t.validate_row(p,dict(row,attempts=[first]))

    def test_tied_label_probabilities_defer(self):
        p,row=self.row()
        keys=list(t.options(p))
        logs=[(math.log(.5/len(keys)),i) for i in row["label_ids"]]
        row["attempts"][0]["scores"]=logs
        row["answer"].update(probabilities=dict.fromkeys(keys,1/len(keys)),confidence=0.)
        self.assertEqual(t.validate_row(p,row),"DEFER")

    def test_partial_roster_is_not_complete(self):
        p,row=self.row()
        # The first packet has four candidates.
        self.assertEqual(p,t.roster()[0])
        result=t.summarize([row])
        self.assertEqual(result["observed_packets"],1)
        self.assertEqual(result["physical_calls"],1)
        self.assertEqual(result["deterministic_deferrals"],0)
        with self.assertRaises(ValueError):
            t.summarize([row,row])


if __name__=="__main__":
    unittest.main()
