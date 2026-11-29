import unittest
from copy import deepcopy
from verify_trace import validate_curve
from batch import KS

class VerifyCurve(unittest.TestCase):
    def setUp(self):
        self.a={'eligible':3,'full':{'hit':1,'total':1,'all':True},
                'curve':{str(k):{'hit':int(k>=3),'total':1,'all':k>=3,'bytes':100 if k==1 else 300} for k in KS}}
    def test_valid_curve(self):
        validate_curve(self.a,1)
    def test_invalid_fields_and_nonmonotonic_bytes(self):
        for field,value in [('total',2),('all',True),('bytes',-1),('bytes',True),('hit',2)]:
            a=deepcopy(self.a);a['curve']['1'][field]=value
            with self.subTest(field=field,value=value),self.assertRaises(AssertionError):
                validate_curve(a,1)
        a=deepcopy(self.a);a['curve']['3']['bytes']=50
        with self.assertRaises(AssertionError):validate_curve(a,1)
    def test_empty(self):
        a={'eligible':0,'full':{'hit':0,'total':1,'all':False},
           'curve':{str(k):{'hit':0,'total':1,'all':False,'bytes':2} for k in KS}}
        validate_curve(a,1)
