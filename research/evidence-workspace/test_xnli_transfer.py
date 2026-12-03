import unittest
from xnli_transfer import select, selection, comparison, cases_for, ARMS
from nli_encoder import pair_digest

def row(i,lang,label="neutral",premise=None):
    return dict(pairID=str(i),language=lang,gold_label=label,
                sentence1=premise or f"premise-{i}-{lang}",sentence2=f"hypothesis-{i}-{lang}")

class XnliTransferTest(unittest.TestCase):
    def test_alignment_and_selection(self):
        rows=[row(i,lang,label) for i,label in enumerate(("entailment","neutral","contradiction"))
              for lang in ("ru","en")]
        rows += [row(3,"ru"),row(3,"en","contradiction"),row(4,"ru")]
        picked=select(rows,1)
        self.assertEqual(picked,select(list(reversed(rows)),1))
        self.assertEqual(set(c["gold"] for c in picked),{"S","C","N"})
        self.assertEqual({c["id"] for c in picked},{"0","1","2"})
        self.assertEqual(len(selection(picked)["cases"]),3)
        with self.assertRaises(ValueError):
            select(rows+[rows[0]],1)
        with self.assertRaises(ValueError):
            select(rows,2)

    def test_paired_results_and_no_gold_in_hash(self):
        cases=[dict(id="1",gold="S"),dict(id="2",gold="N"),dict(id="3",gold="C")]
        self.assertEqual(comparison(cases,{"1":"S","2":"C","3":"C"},{"1":"C","2":"N","3":"C"}),
                         dict(observed=3,both_correct=1,improved=1,regressed=1,neither=0))
        c=dict(id="1",gold="S",ru=["r1","r2"],en=["e1","e2"],azure=["a1","a2"])
        out=cases_for([c])
        self.assertEqual([x["suite"] for x in out],list(ARMS))
        self.assertEqual(pair_digest(out[0]),pair_digest(dict(out[0],gold="N")))

    def test_rejected_response_survives_private_journal(self):
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from xnli_transfer import journal_response
        row=dict(response={"unexpected":"synthetic response"})
        def reject(_):
            raise ValueError("admission")
        with TemporaryDirectory() as d:
            root=Path(d)
            pending=root/"response.pending.json"
            admitted=root/"clef.jsonl"
            with self.assertRaisesRegex(ValueError,"admission"):
                journal_response(pending,admitted,row,reject)
            self.assertEqual(json.loads(pending.read_bytes()),row)
            self.assertFalse(admitted.exists())

    def test_malformed_azure_response_survives_before_parse(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from xnli_transfer import translation_mapping
        with TemporaryDirectory() as d:
            raw=b'{malformed'
            p=Path(d)/"raw"
            with self.assertRaises(ValueError):
                translation_mapping(p,raw,["test"])
            self.assertEqual(p.read_bytes(),raw)

    def test_oversized_azure_response_survives_before_rejection(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from xnli_transfer import translation_mapping
        with TemporaryDirectory() as d:
            raw=b"x"*65537
            p=Path(d)/"raw"
            with self.assertRaisesRegex(ValueError,"translation transport"):
                translation_mapping(p,raw,["test"])
            self.assertEqual(p.read_bytes(),raw)
