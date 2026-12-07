"""NIM-specific profile and served-identity qualification; no network."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'runs/20261204-native-packet-matched-qa'))
import nim_pair as n


class NimMatchedTest(unittest.TestCase):
    def test_native_wire_preserves_messages(self):
        for arm in n.m.ARMS:
            row=json.loads(n.wire(arm))
            self.assertEqual(row['messages'],json.loads(n.m.wire(arm))['messages'])
            self.assertEqual(row['max_tokens'],131072)
            self.assertEqual(row['reasoning_effort'],'high')
            self.assertNotIn('provider',row)

    def project(self,model,done=True):
        answers={k:dict(value=v,reason='test') for k,v in n.m.expected('compact').items()}
        event=dict(model=model,choices=[dict(index=0,delta={'content':json.dumps(answers)},finish_reason='stop')],usage={'prompt_tokens':100,'completion_tokens':20,'total_tokens':120})
        raw=b'data: '+json.dumps(event).encode()+b'\n\n'+(b'data: [DONE]\n\n' if done else b'')
        return n.project('compact',raw,dict(http=200,exit=0,reason=None))

    def test_reported_backend_not_weight_identity(self):
        row=self.project(n.BACKEND)
        self.assertEqual(row['outcome'],'COMPLETE')
        self.assertEqual(row['model_identity'],'DIFFERENT_REPORTED_ID')
        self.assertEqual(row['score']['useful_facts'],8)
        self.assertEqual(row['score']['correct'],12)

    def test_unknown_backend_not_accepted(self):
        self.assertEqual(self.project('different')['outcome'],'MODEL_IDENTITY_UNKNOWN')

    def test_incomplete_stream_not_accepted(self):
        self.assertEqual(self.project(n.BACKEND,False)['outcome'],'INCOMPLETE')
