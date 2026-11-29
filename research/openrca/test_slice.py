import unittest
from slice import card, rank
class Contract(unittest.TestCase):
    def test_prior_only_and_empty_reference(self):
        points=[(t,10.) for t in range(20)]+[(20,20.),(21,20.),(22,20.)]+[(t,100.) for t in range(23,50)]
        self.assertIsNone(card(points,0,3,True))
        self.assertEqual(card(points,20,23,True)['baseline_n'],20)
        self.assertEqual(card(points,20,23,False)['baseline_n'],47)
    def test_flat_baseline(self):
        r=card([(t,0.) for t in range(23)],20,23,True)
        self.assertEqual(r['score'],0)
    def test_component_rank(self):
        rows=[{'component':'b','score':3,'metric':'x','file':'f'},{'component':'a','score':3,'metric':'x','file':'f'},{'component':'a','score':4,'metric':'y','file':'f'}]
        self.assertEqual([x['component'] for x in rank(rows)],['a','b'])
        self.assertEqual(len(rank(rows)[0]['metrics']),2)

