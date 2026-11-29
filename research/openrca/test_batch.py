import unittest
from batch import windows_for, recall, ranked_curve
class BatchContract(unittest.TestCase):
    def test_exact_day_and_windows(self):
        rows=[{'instruction':'May 27, 2020, from 01:30 to 02:00'}, {'instruction':'May 28, 2020, from 01:30 to 02:00'}]
        w=windows_for(rows,'2020_05_27')
        self.assertEqual(len(w),1)
        self.assertEqual(w[0][0],0)
        self.assertEqual(w[0][2]-w[0][1],1800000)
    def test_multi_fault_and_missing(self):
        self.assertEqual(recall(['a','b','c'],{'a','z'},3),{'hit':1,'total':2,'all':False})
        self.assertEqual(recall([],{'a'},10),{'hit':0,'total':1,'all':False})
        with self.assertRaises(ValueError): recall([],set(),10)
    def test_curve_retains_full_ranking_and_limits(self):
        cards=[{'component':str(i),'score':float(i),'file':'f','metric':'m'} for i in range(30)]
        ranks=ranked_curve(cards)
        self.assertEqual(len(ranks),30)
        self.assertEqual(ranks[0]['component'],'29')
        self.assertEqual(ranks[-1]['component'],'0')
