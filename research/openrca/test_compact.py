import unittest
from compact import pack, unpack, token_curve
class CompactContract(unittest.TestCase):
    def metric(self,c):
        return dict(file='metric.csv',component=c,metric='cpu',score=1.23,baseline_n=20,window_n=4,median=0.1,mad=0.02,peak_time=123456789,peak_value=-0.0)
    def test_roundtrip_both_forms(self):
        m=self.metric('a')
        single=[dict(component='a',metrics=[m])]
        fusion=[dict(component='a',ranks={'M':1,'T':2},evidence={'M':[m],'T':[dict(m,file='trace_source')]})]
        for a in (single,fusion,[]):
            self.assertEqual(unpack(pack(a)),a)
        self.assertEqual(unpack(pack(fusion))[0]['evidence']['M'][0]['peak_value'].hex(),(-0.0).hex())
    def test_reject_information_loss(self):
        m=self.metric('wrong')
        with self.assertRaises(ValueError):pack([dict(component='a',metrics=[m])])
        m=self.metric('a');m['new_field']=1
        with self.assertRaises(ValueError):pack([dict(component='a',metrics=[m])])
    def test_budget_includes_schema_and_stops_at_first_overflow(self):
        rows=[dict(component='a',metrics=[self.metric('a')]),dict(component='b',metrics=[self.metric('b')])]
        # Test using byte-count proxy, not a claim about tokenization.
        from compact import serialize
        count=lambda s:len(s.encode())
        n=count(serialize(rows[:1],True))
        c=token_curve(rows,True,count,(n-1,n,n+10000))
        self.assertEqual(c[str(n-1)]['cards'],0)
        self.assertEqual(c[str(n)]['cards'],1)
        self.assertEqual(c[str(n+10000)]['cards'],2)
        self.assertEqual(c[str(n)]['tokens'],n)
