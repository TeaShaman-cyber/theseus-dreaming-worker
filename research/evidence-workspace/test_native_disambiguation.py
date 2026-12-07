"""Offline contract tests for the one-shot candidate diagnostic."""
import io
import tempfile
from unittest.mock import patch
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'runs/20261204-native-property-disambiguation'))
import dispatch as d


class DisambiguationTest(unittest.TestCase):
    def decisions(self):
        return {'decisions':[{'id':row['id'],'key':'UNKNOWN','reason':'control'} for row in d.batch()]}

    def test_exact_roster_and_candidate_membership(self):
        rows=self.decisions()
        self.assertEqual(d.parse(json.dumps(rows)),rows['decisions'])
        rows['decisions'][0]['key']=d.batch()[0]['candidates'][0]['id']
        self.assertEqual(d.parse(json.dumps(rows)),rows['decisions'])
        rows['decisions'][0]['key']='foreign'
        with self.assertRaises(ValueError):d.parse(json.dumps(rows))

    def test_reject_duplicate_and_missing_decisions(self):
        rows=self.decisions();rows['decisions'].pop()
        with self.assertRaises(ValueError):d.parse(json.dumps(rows))
        with self.assertRaises(ValueError):d.parse('{"decisions":[],"decisions":[]}')
        rows=self.decisions();rows['decisions'][1]=rows['decisions'][0]
        with self.assertRaises(ValueError):d.parse(json.dumps(rows))

    def test_wire_excludes_gold_and_source_values(self):
        request=json.loads(d.wire());payload=json.loads(request['messages'][1]['content'])
        self.assertEqual(payload,{'rows':d.batch()})
        self.assertNotIn('expected',request['messages'][1]['content'])
        self.assertEqual(request['model'],d.MODEL)
        self.assertEqual(request['max_tokens'],131072)
        self.assertNotIn('tools',request)

    def test_terminal_and_identity(self):
        def raw(model,done=True,tool=False):
            delta={'content':json.dumps(self.decisions())}
            if tool:delta['tool_calls']=[{'index':0}]
            event={'model':model,'choices':[{'index':0,'delta':delta,'finish_reason':'stop'}]}
            return b'data: '+json.dumps(event).encode()+b'\n\n'+(b'data: [DONE]\n\n' if done else b'')
        meta={'http':200,'exit':0,'reason':None}
        self.assertEqual(d.project(raw(d.BACKEND),meta)['outcome'],'COMPLETE')
        for response in (raw(d.BACKEND,False),raw('other'),raw(d.BACKEND,tool=True)):
            self.assertNotEqual(d.project(response,meta)['outcome'],'COMPLETE')
        self.assertNotEqual(d.project(b'',dict(meta,http=429))['outcome'],'COMPLETE')

    def test_retired_run_never_dispatches(self):
        with patch.object(d, 'preflight', side_effect=AssertionError('network forbidden')):
            with self.assertRaisesRegex(ValueError,'read-only'):
                d.run()

    def test_frozen_request_identity(self):
        payload=d.wire()
        d.verify_frozen_wire(payload)
        with self.assertRaisesRegex(ValueError,'frozen request'):
            d.verify_frozen_wire(payload+b' ')

    def test_partial_capture_is_explicitly_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with patch.object(d,'ROOT',root):
                self.assertEqual(d.replay()['outcome'],'ATTEMPT_OUTCOME_UNKNOWN')
                (root/d.REQUEST_FILE).write_bytes(d.wire())
                (root/d.REQUEST_FILE).chmod(0o600)
                self.assertEqual(d.replay()['outcome'],'ATTEMPT_OUTCOME_UNKNOWN')

    def test_missing_capture_root_is_explicitly_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(d, 'ROOT', Path(tmp)/'absent'):
                self.assertEqual(d.replay()['outcome'], 'ATTEMPT_OUTCOME_UNKNOWN')
