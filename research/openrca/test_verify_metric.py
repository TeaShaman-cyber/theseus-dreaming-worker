import json, pathlib, shutil, subprocess, sys, tempfile, unittest
ROOT=pathlib.Path(__file__).resolve().parent
class MetricArchive(unittest.TestCase):
    def test_reject_corrupt_total_and_non_lfs_digest(self):
        with tempfile.TemporaryDirectory() as td:
            base=pathlib.Path(td)
            archive=base/'runs/metric'
            shutil.copytree(ROOT.parent/'runs/20261129-openrca-telecom',archive)
            meta=base/'openrca';meta.mkdir()
            for name in ('manifest.json','non-lfs-digests.json'):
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
            for name in ('manifest.json','non-lfs-digests.json'):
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
