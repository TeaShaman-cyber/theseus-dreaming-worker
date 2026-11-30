import json
import pathlib
import unittest
from comprehension_fixtures import cases, freeze, oracle
from compact import unpack

class ComprehensionFixtures(unittest.TestCase):
    def test_frozen_packets_and_independent_gold(self):
        packets=freeze()
        self.assertEqual(len(packets),6)
        self.assertEqual(len({p['id'] for p in packets}),6)
        for case,packet in zip(cases(),packets,strict=True):
            with self.subTest(case=case['id']):
                self.assertEqual(len(packet['questions']),4)
                self.assertEqual({q['id'] for q in packet['questions']},set(packet['gold']))
                self.assertEqual(oracle(case),packet['gold'])
                self.assertEqual(json.loads(packet['verbose']),case['cards'])
                self.assertEqual(unpack(json.loads(packet['compact'])),case['cards'])
                self.assertEqual(json.dumps(unpack(json.loads(packet['compact'])),sort_keys=True),json.dumps(case['cards'],sort_keys=True))
        self.assertEqual(json.loads(pathlib.Path(__file__).with_name('comprehension-fixtures.json').read_text()),packets)
