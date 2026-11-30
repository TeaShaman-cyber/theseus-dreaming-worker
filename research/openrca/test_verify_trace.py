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
    def test_equal_prefix_requires_equal_bytes(self):
        a=deepcopy(self.a)
        a['curve']['50']['bytes']+=1
        with self.assertRaises(AssertionError):validate_curve(a,1)

    def test_empty(self):
        a={'eligible':0,'full':{'hit':0,'total':1,'all':False},
           'curve':{str(k):{'hit':0,'total':1,'all':False,'bytes':2} for k in KS}}
        validate_curve(a,1)

class VerifyInputIdentity(unittest.TestCase):
    def test_reject_coordinated_digest_forgery(self):
        import json, pathlib, shutil, tempfile
        from verify_trace import aggregate
        root=pathlib.Path(__file__).resolve().parent.parent/'runs'
        with tempfile.TemporaryDirectory() as td:
            baseline=pathlib.Path(td)/'baseline'
            trace=pathlib.Path(td)/'trace'
            shutil.copytree(root/'20261129-openrca-telecom',baseline)
            shutil.copytree(root/'20261129-openrca-trace',trace)
            aggregate(trace,baseline)
            for d in (baseline,trace):
                p=d/'2020_04_11.json'
                r=json.loads(p.read_text())
                next(x for x in r['files'] if x['path']=='Telecom/query.csv')['sha256']='0'*64
                p.write_text(json.dumps(r))
            with self.assertRaises((AssertionError,ValueError)):
                aggregate(trace,baseline)

    def test_span_counts_are_integral(self):
        import json, pathlib, shutil, tempfile
        from verify_trace import aggregate
        root=pathlib.Path(__file__).resolve().parent.parent/'runs'
        with tempfile.TemporaryDirectory() as td:
            trace=pathlib.Path(td)/'trace'
            shutil.copytree(root/'20261129-openrca-trace',trace)
            p=trace/'2020_04_11.json'
            original=p.read_bytes()
            for key in ('valid','invalid','jdbc_target'):
                d=json.loads(original);d['span_counts'][key]+=0.5
                p.write_text(json.dumps(d))
                with self.subTest(key=key),self.assertRaises(AssertionError):
                    aggregate(trace,root/'20261129-openrca-telecom')

    def test_boolean_duration_is_not_a_number(self):
        import json, pathlib, shutil, tempfile
        from verify_trace import aggregate
        root=pathlib.Path(__file__).resolve().parent.parent/'runs'
        with tempfile.TemporaryDirectory() as td:
            trace=pathlib.Path(td)/'trace'
            shutil.copytree(root/'20261129-openrca-trace',trace)
            p=trace/'2020_04_11.json'
            d=json.loads(p.read_text());d['seconds']=True
            p.write_text(json.dumps(d))
            with self.assertRaises(AssertionError):
                aggregate(trace,root/'20261129-openrca-telecom')

    def test_reject_corrupt_retained_volume_metadata(self):
        import json, pathlib, shutil, tempfile
        from verify_trace import aggregate
        root=pathlib.Path(__file__).resolve().parent.parent/'runs'
        with tempfile.TemporaryDirectory() as td:
            trace=pathlib.Path(td)/'trace'
            shutil.copytree(root/'20261129-openrca-trace',trace)
            p=trace/'2020_04_11.json';original=p.read_bytes()
            for group,key,value in [('bucket_counts','source',-1),('bucket_counts','target',1066),('series_counts','M',2061),('series_counts','T',109),('series_counts','D',True)]:
                d=json.loads(original);d[group][key]=value
                p.write_text(json.dumps(d))
                with self.subTest(group=group,key=key),self.assertRaises(AssertionError):
                    aggregate(trace,root/'20261129-openrca-telecom')

    def test_span_counts_bound_to_frozen_day(self):
        import json, pathlib, shutil, tempfile
        from verify_trace import aggregate
        root=pathlib.Path(__file__).resolve().parent.parent/'runs'
        with tempfile.TemporaryDirectory() as td:
            trace=pathlib.Path(td)/'trace'
            shutil.copytree(root/'20261129-openrca-trace',trace)
            p=trace/'2020_04_11.json'
            original=p.read_bytes()
            for key in ('valid','invalid','jdbc_target'):
                d=json.loads(original)
                d['span_counts'][key]+=1
                p.write_text(json.dumps(d))
                with self.subTest(key=key),self.assertRaises(AssertionError):
                    aggregate(trace,root/'20261129-openrca-telecom')

    def test_growing_trace_prefix_requires_strict_byte_growth(self):
        import json, pathlib, shutil, tempfile
        from verify_trace import aggregate
        root=pathlib.Path(__file__).resolve().parent.parent/'runs'
        with tempfile.TemporaryDirectory() as td:
            trace=pathlib.Path(td)/'trace'
            shutil.copytree(root/'20261129-openrca-trace',trace)
            p=trace/'2020_05_22.json'
            d=json.loads(p.read_text())
            a=next(r for r in d['rows'] if r['row_id']==6)['arms']['retrospective']['T']
            self.assertGreaterEqual(a['eligible'],3)
            self.assertGreater(a['curve']['3']['bytes'],a['curve']['1']['bytes'])
            a['curve']['3']['bytes']=a['curve']['1']['bytes']
            p.write_text(json.dumps(d))
            with self.assertRaises(AssertionError):
                aggregate(trace,root/'20261129-openrca-telecom')

    def test_exact_trace_outcomes_reject_plausible_forgery(self):
        import json, pathlib, shutil, tempfile
        from verify_trace import aggregate
        root=pathlib.Path(__file__).resolve().parent.parent/'runs'
        with tempfile.TemporaryDirectory() as td:
            trace=pathlib.Path(td)/'trace'
            shutil.copytree(root/'20261129-openrca-trace',trace)
            p=trace/'2020_05_28.json'
            d=json.loads(p.read_text())
            arm=next(r for r in d['rows'] if r['row_id']==37)['arms']['retrospective']['T']
            self.assertEqual(arm['curve']['1']['hit'],0)
            arm['curve']['1'].update(hit=1,all=True)
            p.write_text(json.dumps(d))
            with self.assertRaises(AssertionError):
                aggregate(trace,root/'20261129-openrca-telecom')
