import unittest
from copy import deepcopy
from verify_token import validate_token
class TokenReceipt(unittest.TestCase):
    def setUp(self):
        self.arm={'eligible':3,'full':{'hit':1,'total':1,'all':True},
          'curve':{'1':{'hit':0},'3':{'hit':1},'10':{'hit':1},'20':{'hit':1},'50':{'hit':1}},
          'token_curve':{k:{'full_tokens':200,'top10_tokens':200,'curve':{str(b):{'hit':1,'all':True,'total':1,'cards':3,'tokens':200} for b in (256,512,1024,2048,4096)}} for k in ('compact','verbose')}}
    def test_valid(self):validate_token(self.arm)
    def test_reject_invalid(self):
        for k,v in [('tokens',257),('total',2),('cards',4),('all',False),('hit',0)]:
            a=deepcopy(self.arm);a['token_curve']['compact']['curve']['256'][k]=v
            with self.subTest(k=k),self.assertRaises(AssertionError):validate_token(a)
