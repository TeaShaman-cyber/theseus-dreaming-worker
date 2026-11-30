import json
import pathlib
import shutil
import tempfile
import unittest
from verify_budget import verify
from verify_token import verify as verify_tokens

RUNS=pathlib.Path(__file__).resolve().parent.parent/'runs'
METRIC=RUNS/'20261129-openrca-telecom'
TRACE=RUNS/'20261129-openrca-trace'
BUDGET=RUNS/'20261129-openrca-budget'
TOKEN=RUNS/'20261129-openrca-token'

class ArchiveIntegrity(unittest.TestCase):
    def test_identical_byte_prefix_rejects_changed_size(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)/'budget'
            shutil.copytree(BUDGET,root)
            p=root/'2020_05_26.json'
            d=json.loads(p.read_text())
            a=next(r for r in d['rows'] if r['row_id']==22)['arms']['retrospective']['T']['budget_curve']
            self.assertEqual(a['8192']['cards'],a['16384']['cards'])
            a['16384']['bytes']=5000
            p.write_text(json.dumps(d))
            with self.assertRaises((AssertionError,ValueError)):verify(root,TRACE,METRIC)

    def test_full_and_top10_counts_bound_to_original_receipt(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)/'token'
            shutil.copytree(TOKEN,root)
            p=root/'2020_05_23.json'
            original=p.read_bytes()
            for field in ('full_tokens','top10_tokens'):
                d=json.loads(original)
                a=next(r for r in d['rows'] if r['row_id']==10)['arms']['retrospective']['M']['token_curve']['verbose']
                a[field]=1
                p.write_text(json.dumps(d))
                with self.subTest(field=field),self.assertRaises((AssertionError,ValueError)):verify_tokens(root,BUDGET)

    def test_fixed_budget_counts_are_integers(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)/'budget'
            shutil.copytree(BUDGET,root)
            p=root/'2020_05_31.json'
            original=p.read_bytes()
            for field,value in [('cards',2.5),('bytes',True),('hit',False),('total',True),('all',1)]:
                d=json.loads(original)
                a=next(r for r in d['rows'] if r['row_id']==47)['arms']['retrospective']['M']['budget_curve']['1024']
                a[field]=value
                p.write_text(json.dumps(d))
                with self.subTest(field=field),self.assertRaises(AssertionError):
                    verify(root,TRACE,METRIC)

    def test_empty_prefix_is_exactly_two_bytes(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)/'budget'
            shutil.copytree(BUDGET,root)
            p=root/'2020_04_11.json'
            d=json.loads(p.read_text())
            a=next(r for r in d['rows'] if r['row_id']==0)['arms']['causal']['M']['budget_curve']
            for point in a.values():
                self.assertEqual(point['cards'],0)
                point['bytes']=1000
            p.write_text(json.dumps(d))
            with self.assertRaises(AssertionError):
                verify(root,TRACE,METRIC)

    def test_exact_budget_hit_rejects_plausible_forgery(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)/'budget'
            shutil.copytree(BUDGET,root)
            p=root/'2020_04_11.json'
            d=json.loads(p.read_text())
            a=next(r for r in d['rows'] if r['row_id']==0)['arms']['retrospective']['M']['budget_curve']['16384']
            self.assertEqual(a['hit'],0)
            a.update(hit=1,all=True)
            p.write_text(json.dumps(d))
            with self.assertRaises(AssertionError):
                verify(root,TRACE,METRIC)
