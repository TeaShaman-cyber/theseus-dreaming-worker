import unittest
from budget import prefix, encoded_size, bounds
class BudgetContract(unittest.TestCase):
    def test_whole_card_exact_boundary(self):
        cards=[{'component':'a','v':'é'},{'component':'b','v':'xyz'}]
        size=encoded_size(cards[:1])
        self.assertEqual(prefix(cards,size),cards[:1])
        self.assertEqual(prefix(cards,size-1),[])
        self.assertEqual(prefix(cards,encoded_size(cards)),cards)
    def test_never_skip_first_oversized(self):
        self.assertEqual(prefix([{'v':'x'*100},{'v':1}],20),[])
    def test_empty_and_invalid_budget(self):
        self.assertEqual(prefix([],2),[])
        with self.assertRaises(ValueError):prefix([],1)
    def test_bounds_without_interpolation(self):
        a={'full':{'hit':1,'total':1},'curve':{'1':{'bytes':100,'hit':0},'3':{'bytes':300,'hit':1}}}
        self.assertEqual(bounds(a,200),(0,1))
        self.assertEqual(bounds(a,300),(1,1))
        self.assertEqual(bounds(a,99),(0,0))
