"""One fixed pair; external calls replaced by explicit test receipts."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'runs/20261204-native-packet-matched-qa'))
import matched_pair as p


class MatchedPairTest(unittest.TestCase):
    def run_control(self, outcomes, remaining=(2,1)):
        calls=[]
        def fake_capture(arm,root,guard,source):
            calls.append(arm)
            return {'outcome': outcomes[arm]}
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'pair'
            with patch.object(p,'ROOT',root), patch.object(p.m.j,'preflight',side_effect=[{'quota':{'remaining':q}} for q in remaining]), patch.object(p.m,'capture_arm',side_effect=fake_capture):
                result=p.execute('test-head')
                self.assertEqual(json.loads((root/'pair-result.json').read_text()),result)
                with self.assertRaises(FileExistsError):
                    p.execute('test-head')
            return calls,result

    def test_complete_order(self):
        calls,row=self.run_control({'compact':'COMPLETE','expanded':'COMPLETE'})
        self.assertEqual(calls,['compact','expanded'])
        self.assertEqual(row['status'],'COMPLETE')

    def test_failure_stops_pair(self):
        calls,row=self.run_control({'compact':'INCOMPLETE'})
        self.assertEqual(calls,['compact'])
        self.assertEqual(row['arms']['expanded'],'NOT_STARTED')

    def test_quota_guard_prevents_dispatch(self):
        calls,row=self.run_control({},remaining=(1,))
        self.assertEqual(calls,[])
        self.assertEqual(row['status'],'INCOMPLETE')
        self.assertEqual(row['arms'],{'compact':'NOT_STARTED','expanded':'NOT_STARTED'})

    def test_second_guard_prevents_dispatch(self):
        calls,row=self.run_control({'compact':'COMPLETE'},remaining=(2,0))
        self.assertEqual(calls,['compact'])
        self.assertEqual(row['arms']['expanded'],'NOT_STARTED')

    def test_capture_exception_is_not_retried(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'pair'
            with patch.object(p,'ROOT',root), patch.object(p.m.j,'preflight',return_value={'quota':{'remaining':2}}), patch.object(p.m,'capture_arm',side_effect=OSError('synthetic')) as invoke:
                row=p.execute('test-head')
                self.assertEqual(row['arms'],{'compact':'ATTEMPT_OUTCOME_UNKNOWN','expanded':'NOT_STARTED'})
                self.assertEqual(invoke.call_count,1)

    def test_guard_exception_is_not_a_model_call(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'pair'
            with patch.object(p,'ROOT',root), patch.object(p.m.j,'preflight',side_effect=ValueError('synthetic')), patch.object(p.m,'capture_arm') as invoke:
                row=p.execute('test-head')
                self.assertEqual(row['arms'],{'compact':'NOT_STARTED','expanded':'NOT_STARTED'})
                invoke.assert_not_called()
