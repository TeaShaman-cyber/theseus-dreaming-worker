"""Shared readout/observation invariants after extracting the common driver."""
import io
import unittest
from unittest.mock import Mock, patch

import tdecision_pairs as pairs
import tdecision_probe as t


class SharedObservationTest(unittest.TestCase):
    def client(self,n):
        c=Mock()
        prompt=[4,5,6]
        ids=list(range(100,100+n))
        c._llama_vocab=1000
        c._plan.return_value=(dict(input_ids=[prompt]),["plan"])
        c._llama_calls.return_value=[(ids,dict(prompt=prompt,n_predict=1,
            cache_prompt=False,n_probs=256,post_sampling_probs=False))]
        c._answer.return_value=dict(model=t.MODEL,answers={"selection":{"answer":"test"}},
                                     usage=dict(input_tokens=3,output_tokens=0))
        return c,ids

    def test_complete_label_readout_does_not_retry(self):
        c,ids=self.client(11)
        with patch.object(t,"physical_call",return_value=({"attempt":1},"raw")) as call:
            row=t.observe_question(c,{"state":"fixture"},{"query":"q"},"selection",11,io.BytesIO())
        self.assertEqual(call.call_count,1)
        self.assertEqual(row["label_ids"],ids)
        self.assertEqual(row["attempts"],[{"attempt":1}])
        self.assertEqual(row["answer"],{"answer":"test"})

    def test_retry_only_once_and_only_full_vocabulary(self):
        c,_=self.client(7)
        with patch.object(t,"physical_call",side_effect=[({},None),({},None)]) as call:
            with self.assertRaisesRegex(ValueError,"missing label IDs"):
                t.observe_question(c,{},{"query":"q"},"selection",7,io.BytesIO())
        self.assertEqual([x.args[1]["n_probs"] for x in call.call_args_list],[256,1000])
        c._answer.assert_not_called()

    def test_invalid_runtime_contract_precedes_calls(self):
        c,_=self.client(7)
        c._llama_calls.return_value[0][1]["cache_prompt"]=True
        with patch.object(t,"physical_call") as call:
            with self.assertRaisesRegex(ValueError,"adapter/runtime contract"):
                t.observe_question(c,{},{"query":"q"},"selection",7,io.BytesIO())
        call.assert_not_called()

    def test_structural_deferral_has_no_adapter_call(self):
        p=next(x for x in pairs.roster() if len(x["ids"])<2)
        c=Mock()
        self.assertEqual(pairs.observe(c,p,io.BytesIO()),pairs.deferred_row(p))
        self.assertEqual(c.mock_calls,[])
