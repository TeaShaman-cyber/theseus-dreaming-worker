import collections
import unittest

from choice_comprehension import roster, summarize, validate_row


class ChoiceComprehension(unittest.TestCase):
    def test_complete_counterbalanced_pairs(self):
        rows = roster()
        self.assertEqual(len(rows), 144)
        groups = collections.defaultdict(list)
        for row in rows:
            groups[row["id"], row["question"], row["arm"]].append(row)
            self.assertEqual(len(set(row["options"])), 3)
            self.assertNotIn("gold", row["messages"][1]["content"])
        self.assertEqual(len(groups), 48)
        for group in groups.values():
            self.assertEqual(sorted(r["gold_index"] for r in group), [0, 1, 2])
            self.assertEqual(len({r["request_sha256"] for r in group}), 3)
        for i in range(0, len(rows), 2):
            a, b = rows[i:i+2]
            self.assertEqual((a["id"], a["question"], a["rotation"], a["options"], a["gold_index"]),
                             (b["id"], b["question"], b["rotation"], b["options"], b["gold_index"]))
            self.assertEqual({a["arm"], b["arm"]}, {"verbose", "compact"})

    @staticmethod
    def receipt(req, logits):
        return dict(kind="attempt", request_sha256=req["request_sha256"],
                    prompt_tokens=400, candidate_tokens=[55,56,57], logits=logits,
                    seconds=0.1)

    def test_perfect_and_position_baselines(self):
        rows = roster()
        perfect = [self.receipt(r, [1.0 if i == r["gold_index"] else 0.0 for i in range(3)]) for r in rows]
        result = summarize(perfect)
        self.assertTrue(result["complete"])
        self.assertEqual(result["pairs"],72)
        self.assertEqual(result["discordance"]["both_correct"],72)
        for arm in ("verbose","compact"):
            self.assertEqual(result["arms"][arm]["correct"],72)
            self.assertEqual(result["arms"][arm]["all_rotations_correct"],24)
        fixed = summarize([self.receipt(r,[1.0,0.0,0.0]) for r in rows])
        self.assertEqual(fixed["arms"]["verbose"]["correct"],24)
        self.assertEqual(fixed["arms"]["compact"]["correct"],24)
        self.assertEqual(fixed["arms"]["compact"]["all_rotations_correct"],0)

    def test_invalid_or_partial_receipt(self):
        r = roster()[0]
        a = self.receipt(r,[0.0,0.0,0.0])
        res = summarize([a])
        self.assertFalse(res["complete"])
        self.assertEqual(res["arms"][r["arm"]]["abstained"],1)
        self.assertEqual(res["pairs"],0)
        for bad in ({"logits":[True,0.0,0.0]}, {"logits":[float("inf"),0,0]},
                    {"candidate_tokens":[55,55,57]}, {"prompt_tokens":True},
                    {"request_sha256":"0"*64}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate_row(r,{**a,**bad})

    def test_receipt_identity_and_recomputed_summary(self):
        import json
        from choice_comprehension import roster_sha, verify_receipt
        from cpu_comprehension import MODEL, REVISION, MODEL_FILES, VERSIONS, ROOT, MAX_PROMPT, file_sha
        header=dict(kind="header",protocol="single-token-choice-v1",model=MODEL,revision=REVISION,
                    files=MODEL_FILES,versions=VERSIONS,device="cpu",dtype="float32",seed=7,threads=4,
                    max_prompt_tokens=MAX_PROMPT,forward_limit=144,fixture_sha256=file_sha(ROOT/"comprehension-fixtures.json"),
                    roster_sha256=roster_sha(),source_sha="a"*40,run_id="12",run_attempt="1")
        rows=[self.receipt(r,[1.,0.,0.]) for r in roster()]
        terminal=dict(kind="summary",result=summarize(rows))
        def wire(records):
            return ("\n".join(json.dumps(x) for x in records)+"\n").encode()
        self.assertEqual(verify_receipt(wire([header,*rows,terminal]))["status"],"COMPLETE")
        self.assertEqual(verify_receipt(wire([header,*rows]))["status"],"PARTIAL")
        with self.assertRaises(ValueError):
            verify_receipt(wire([{**header,"forward_limit":True},*rows,terminal]))
        terminal["result"]["arms"]["compact"]["correct"]=72
        with self.assertRaises(ValueError):
            verify_receipt(wire([header,*rows,terminal]))
