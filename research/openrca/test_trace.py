import unittest
from trace_batch import aggregate_spans, fuse, trace_series
class TraceContract(unittest.TestCase):
    def test_sources_and_jdbc_targets(self):
        rows=[dict(callType='JDBC',startTime='60000',elapsedTime='2',success='True',cmdb_id='a',dsName='db'),
              dict(callType='JDBC',startTime='61000',elapsedTime='4',success='False',cmdb_id='a',dsName='db'),
              dict(callType='RPC',startTime='61000',elapsedTime='8',success='True',cmdb_id='a',dsName='ignored')]
        src,dst,stats=aggregate_spans(rows)
        self.assertEqual(stats['valid'],3)
        self.assertEqual(stats['jdbc_target'],2)
        self.assertEqual(src[('a','JDBC',60000)],[2,6.,1])
        self.assertEqual(dst[('db','JDBC',60000)],[2,6.,1])
        self.assertEqual(trace_series(dst,'target')[('target','db','JDBC.mean_elapsed')],[(60000,3.)])
        self.assertNotIn(('ignored','RPC',60000),dst)
    def test_invalid_not_silent_success(self):
        rows=[dict(callType='JDBC',startTime='60000',elapsedTime='nan',success='True',cmdb_id='a',dsName='db'),
              dict(callType='JDBC',startTime='60000',elapsedTime='2',success='unknown',cmdb_id='a',dsName='db')]
        src,dst,stats=aggregate_spans(rows)
        self.assertEqual(stats['invalid'],2)
        self.assertEqual(src,{})
        self.assertEqual(dst,{})
    def test_fusion_keeps_all_candidates_and_provenance(self):
        a=[{'component':'a','metrics':[]},{'component':'b','metrics':[]}]
        b=[{'component':'b','metrics':[]},{'component':'c','metrics':[]}]
        result=fuse({'M':a,'T':b})
        self.assertEqual([x['component'] for x in result],['b','a','c'])
        self.assertEqual(result[0]['ranks'],{'M':2,'T':1})
        self.assertEqual(fuse({'M':[],'T':[]}),[])
