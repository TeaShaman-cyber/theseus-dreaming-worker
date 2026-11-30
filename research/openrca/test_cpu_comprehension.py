import json
import pathlib
import unittest
from cpu_comprehension import score, requests, summarize, validate_row

ROOT=pathlib.Path(__file__).parent
FIXTURES=json.loads((ROOT/'comprehension-fixtures.json').read_text())

class CPUComprehension(unittest.TestCase):
    def test_exact_json_and_null(self):
        f={'gold':{'q1':0,'q2':None}}
        self.assertEqual(score(f,'{"q1":0,"q2":null}')['correct'],2)
        self.assertEqual(score(f,'{"q1":false,"q2":null}')['correct'],1)
        for raw in ('{"q1":0}','{"q1":0,"q2":null,"q3":0}','{"q1":1,"q1":0,"q2":null}','{"q1":NaN,"q2":null}','{"q1":1e999,"q2":null}'):
            with self.subTest(raw=raw):
                self.assertEqual(score(f,raw)['status'],'REJECTED')
    def test_pair_order_and_no_gold(self):
        rows=requests(FIXTURES)
        self.assertEqual(len(rows),12)
        for i in range(6):
            a,b=rows[2*i:2*i+2]
            self.assertEqual([a['arm'],b['arm']],['verbose','compact'] if i%2==0 else ['compact','verbose'])
            self.assertEqual(a['id'],b['id'])
            self.assertEqual(a['messages'][0],b['messages'][0])
            self.assertNotIn('"gold"',json.dumps([a,b]))
    def test_length_not_quality_success_and_partial_not_complete(self):
        f=FIXTURES[0]
        req=requests(FIXTURES)[0]
        a=dict(id=req['id'],arm=req['arm'],request_sha256=req['request_sha256'],
               prompt_tokens=300,completion_tokens=256,finish='length',
               raw=json.dumps(f['gold']),seconds=1.0)
        validate_row(req,a)
        result=summarize(FIXTURES,[a])
        self.assertFalse(result['complete'])
        self.assertEqual(result['arms']['verbose']['correct'],0)
        self.assertEqual(result['arms']['verbose']['length'],1)
        self.assertEqual(result['arms']['compact']['attempted'],0)
        with self.assertRaises(ValueError):
            validate_row(req,{**a,'completion_tokens':257})
        with self.assertRaises(ValueError):
            validate_row(req,{**a,'prompt_tokens':True})
        with self.assertRaises(ValueError):
            summarize(FIXTURES,[{**a,'request_sha256':'0'*64}])

    def test_receipt_replay_rejects_tampered_header_and_summary(self):
        import tempfile
        from cpu_comprehension import MODEL, REVISION, MODEL_FILES, MAX_NEW, MAX_PROMPT, file_sha, verify_receipt
        header=dict(kind='header',model=MODEL,revision=REVISION,files=MODEL_FILES,
                    source_sha='a'*40,fixture_sha256=file_sha(ROOT/'comprehension-fixtures.json'),
                    system_sha256=file_sha(ROOT/'comprehension-system.txt'),
                    max_new_tokens=MAX_NEW,max_prompt_tokens=MAX_PROMPT,
                    versions={'torch':'2.8.0+cpu','transformers':'5.9.0','huggingface-hub':'1.33.0'},
                    device='cpu',dtype='float32',seed=7,threads=4,run_id='123',run_attempt='1')
        by_id={c['id']:c for c in FIXTURES}
        rows=[dict(kind='attempt',id=r['id'],arm=r['arm'],request_sha256=r['request_sha256'],
                   prompt_tokens=300,completion_tokens=32,finish='stop',
                   raw=json.dumps(by_id[r['id']]['gold']),seconds=1.0) for r in requests(FIXTURES)]
        terminal=dict(kind='summary',result=summarize(FIXTURES,rows),seconds=20,peak_rss_kib=1000)
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td)/'receipt.jsonl'
            def write(records):
                p.write_text(''.join(json.dumps(r)+'\n' for r in records))
            write([header,*rows,terminal])
            self.assertEqual(verify_receipt(p.read_bytes())['status'],'COMPLETE')
            write([header,*rows])
            self.assertEqual(verify_receipt(p.read_bytes())['status'],'PARTIAL')
            for key,value in [('source_sha',list('a'*40)),('device','cuda'),('threads',True)]:
                with self.subTest(key=key):
                    write([{**header,key:value},*rows,terminal])
                    with self.assertRaises(ValueError):
                        verify_receipt(p.read_bytes())
            t=json.loads(json.dumps(terminal))
            t['result']['complete']=1
            write([header,*rows,t])
            with self.assertRaises(ValueError):
                verify_receipt(p.read_bytes())

    def test_receipt_requires_bounded_bytes_not_a_path(self):
        from cpu_comprehension import MAX_RECEIPT_BYTES, verify_receipt
        for bad in (ROOT / 'comprehension-fixtures.json', b'x' * (MAX_RECEIPT_BYTES + 1)):
            with self.assertRaises(ValueError):
                verify_receipt(bad)
