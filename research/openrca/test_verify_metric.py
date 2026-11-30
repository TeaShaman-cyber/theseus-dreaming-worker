import json, pathlib, shutil, subprocess, sys, tempfile, unittest
ROOT=pathlib.Path(__file__).resolve().parent
class MetricArchive(unittest.TestCase):
    def test_reject_corrupt_total_and_non_lfs_digest(self):
        with tempfile.TemporaryDirectory() as td:
            base=pathlib.Path(td)
            archive=base/'runs/metric'
            shutil.copytree(ROOT.parent/'runs/20261129-openrca-telecom',archive)
            meta=base/'openrca';meta.mkdir()
            for name in ('manifest.json','non-lfs-digests.json','retention-pins.json'):
                shutil.copyfile(ROOT/name,meta/name)
            target=archive/'2020_04_11.json'
            original=target.read_bytes()
            def run():
                return subprocess.run([sys.executable,'-B',str(archive/'verify.py')],capture_output=True)
            self.assertEqual(run().returncode,0)
            for kind in ('total','digest'):
                d=json.loads(original)
                if kind=='total':d['rows'][0]['arms']['retrospective']['curve']['1']['total']=999
                else:
                    next(x for x in d['files'] if x['path']=='Telecom/query.csv')['sha256']='0'*64
                target.write_text(json.dumps(d))
                self.assertNotEqual(run().returncode,0,kind)
                target.write_bytes(original)

    def test_coordinated_impossible_counts_and_duration(self):
        with tempfile.TemporaryDirectory() as td:
            base=pathlib.Path(td)
            archive=base/'runs/metric'
            shutil.copytree(ROOT.parent/'runs/20261129-openrca-telecom',archive)
            meta=base/'openrca';meta.mkdir()
            for name in ('manifest.json','non-lfs-digests.json','retention-pins.json'):
                shutil.copyfile(ROOT/name,meta/name)
            target=archive/'2020_04_11.json'
            agg=archive/'aggregate.json'
            original=target.read_bytes()
            original_agg=agg.read_bytes()
            for kind in ('empty_prefix','values','seconds','series_negative','series_positive'):
                d=json.loads(original);a=json.loads(original_agg)
                if kind=='empty_prefix':
                    d['rows'][0]['arms']['causal']['curve']['50']['bytes']=3
                    a['groups']['all']['causal']['curve']['50']['bytes']+=1
                elif kind=='values':
                    d['metric_values']+=1
                    a['metric_values']+=1
                elif kind.startswith('series_'):
                    d['series']=-1 if kind=='series_negative' else d['series']+1
                else:
                    d['seconds']=-1
                    a['sum_seconds']=sum(d['seconds'] if p==target else json.loads(p.read_text())['seconds'] for p in sorted(archive.glob('2020*.json')))
                target.write_text(json.dumps(d));agg.write_text(json.dumps(a))
                with self.subTest(kind=kind):
                    self.assertNotEqual(subprocess.run([sys.executable,'-B',str(archive/'verify.py')],capture_output=True).returncode,0)

    def test_reject_boolean_full_and_missing_full_curve_and_swapped_day(self):
        with tempfile.TemporaryDirectory() as td:
            base=pathlib.Path(td)
            archive=base/'runs/metric'
            shutil.copytree(ROOT.parent/'runs/20261129-openrca-telecom',archive)
            meta=base/'openrca';meta.mkdir()
            for name in ('manifest.json','non-lfs-digests.json','retention-pins.json'):
                shutil.copyfile(ROOT/name,meta/name)
            p=archive/'2020_05_24.json';q=archive/'2020_05_25.json'
            original=p.read_bytes();other=q.read_bytes()
            for kind in ('boolean_hit','integer_all','missing_curve','wrong_day'):
                d=json.loads(original);e=json.loads(other)
                arm=next(r['arms']['retrospective'] for r in d['rows'] if r['arms']['retrospective']['eligible']>50 and r['arms']['retrospective']['full']['hit']==1)
                if kind=='boolean_hit':arm['full']['hit']=True
                elif kind=='integer_all':arm['full']['all']=int(arm['full']['all'])
                elif kind=='missing_curve':del arm['curve'][str(arm['eligible'])]
                else:d['rows'][0],e['rows'][0]=e['rows'][0],d['rows'][0]
                p.write_text(json.dumps(d));q.write_text(json.dumps(e))
                with self.subTest(kind=kind):
                    self.assertNotEqual(subprocess.run([sys.executable,'-B',str(archive/'verify.py')],capture_output=True).returncode,0)

    def test_growing_prefix_requires_strict_byte_growth(self):
        with tempfile.TemporaryDirectory() as td:
            base=pathlib.Path(td)
            archive=base/'runs/metric'
            shutil.copytree(ROOT.parent/'runs/20261129-openrca-telecom',archive)
            meta=base/'openrca';meta.mkdir()
            for name in ('manifest.json','non-lfs-digests.json','retention-pins.json'):
                shutil.copyfile(ROOT/name,meta/name)
            p=archive/'2020_05_22.json'
            d=json.loads(p.read_text())
            a=next(r for r in d['rows'] if r['row_id']==6)['arms']['retrospective']
            self.assertGreaterEqual(a['eligible'],3)
            delta=a['curve']['3']['bytes']-a['curve']['1']['bytes']
            self.assertGreater(delta,0)
            a['curve']['3']['bytes']=a['curve']['1']['bytes']
            p.write_text(json.dumps(d))
            ap=archive/'aggregate.json'
            aggregate=json.loads(ap.read_text())
            for group in ('all','excluding_discovery_day'):
                aggregate['groups'][group]['retrospective']['curve']['3']['bytes']-=delta
            ap.write_text(json.dumps(aggregate))
            self.assertNotEqual(subprocess.run([sys.executable,'-B',str(archive/'verify.py')],capture_output=True).returncode,0)

    def test_exact_metric_outcomes_reject_coordinated_forgery(self):
        with tempfile.TemporaryDirectory() as td:
            base=pathlib.Path(td)
            archive=base/'runs/metric'
            shutil.copytree(ROOT.parent/'runs/20261129-openrca-telecom',archive)
            meta=base/'openrca';meta.mkdir()
            for name in ('manifest.json','non-lfs-digests.json','retention-pins.json'):
                shutil.copyfile(ROOT/name,meta/name)
            p=archive/'2020_05_28.json'
            d=json.loads(p.read_text())
            arm=next(r for r in d['rows'] if r['row_id']==37)['arms']['retrospective']
            self.assertEqual(arm['curve']['50']['hit'],0)
            arm['curve']['50'].update(hit=1,all=True)
            p.write_text(json.dumps(d))
            ap=archive/'aggregate.json'
            a=json.loads(ap.read_text())
            for group in ('all','excluding_discovery_day'):
                point=a['groups'][group]['retrospective']['curve']['50']
                point['hit']+=1
                point['all_queries']+=1
            ap.write_text(json.dumps(a))
            self.assertNotEqual(subprocess.run([sys.executable,'-B',str(archive/'verify.py')],capture_output=True).returncode,0)
