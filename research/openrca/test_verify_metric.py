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
