"""Aggregate verified daily trace receipts, checking exact parity with frozen metric arm."""
import argparse, hashlib, json, pathlib, math
from batch import DAYS, KS, REV, expected_digest

def validate_curve(arm,total):
    assert type(total) is int and total>0
    eligible=arm['eligible']
    assert type(eligible) is int and eligible>=0
    def point(p):
        assert type(p['total']) is int and p['total']==total
        assert type(p['hit']) is int and 0<=p['hit']<=min(total,eligible)
        assert type(p['all']) is bool and p['all']==(p['hit']==total)
    point(arm['full'])
    assert set(arm['curve'])=={str(k) for k in KS}
    last_hit,last_bytes,last_n=0,2,0
    for k in KS:
        p=arm['curve'][str(k)]
        point(p)
        assert last_hit<=p['hit']<=min(k,arm['full']['hit'])
        assert type(p['bytes']) is int and p['bytes']>=last_bytes
        if not eligible:assert p['bytes']==2
        if eligible<=k:assert p['hit']==arm['full']['hit']
        n=min(k,eligible)
        if n==last_n:assert p['bytes']==last_bytes and p['hit']==last_hit
        if n>last_n:assert p['bytes']>last_bytes
        last_hit,last_bytes,last_n=p['hit'],p['bytes'],n

# Frozen trace counts independently read back from archive commit
# efb8a0068af7b1899d7ed2965e227eb997a230e0; also reproduced by run 46482612163.
VOLUME_PINS={
    '2020_04_11': {'bucket_counts': {'source': 12912, 'target': 1065}, 'series_counts': {'M': 2060, 'T': 108, 'D': 9}},
    '2020_05_22': {'bucket_counts': {'source': 12870, 'target': 1065}, 'series_counts': {'M': 1652, 'T': 108, 'D': 9}},
    '2020_05_23': {'bucket_counts': {'source': 12912, 'target': 1068}, 'series_counts': {'M': 2060, 'T': 108, 'D': 9}},
    '2020_05_24': {'bucket_counts': {'source': 12669, 'target': 1076}, 'series_counts': {'M': 2063, 'T': 108, 'D': 9}},
    '2020_05_25': {'bucket_counts': {'source': 12936, 'target': 1080}, 'series_counts': {'M': 2060, 'T': 108, 'D': 9}},
    '2020_05_26': {'bucket_counts': {'source': 11959, 'target': 1080}, 'series_counts': {'M': 2060, 'T': 105, 'D': 9}},
    '2020_05_27': {'bucket_counts': {'source': 13109, 'target': 1076}, 'series_counts': {'M': 2060, 'T': 114, 'D': 9}},
    '2020_05_28': {'bucket_counts': {'source': 12972, 'target': 1080}, 'series_counts': {'M': 2073, 'T': 114, 'D': 9}},
    '2020_05_29': {'bucket_counts': {'source': 11880, 'target': 1080}, 'series_counts': {'M': 2047, 'T': 99, 'D': 9}},
    '2020_05_30': {'bucket_counts': {'source': 12924, 'target': 1080}, 'series_counts': {'M': 2060, 'T': 108, 'D': 9}},
    '2020_05_31': {'bucket_counts': {'source': 12899, 'target': 1066}, 'series_counts': {'M': 2060, 'T': 108, 'D': 9}},
}

def validate_volume(d,old,day):
    for group in ('bucket_counts','series_counts'):
        values=d[group]
        assert set(values)==set(VOLUME_PINS[day][group])
        assert all(type(v) is int and v>=0 for v in values.values())
        assert values==VOLUME_PINS[day][group]
    assert d['series_counts']['M']==old['series']

def aggregate(root,baseline,*,receipt_kind='trace'):
    assert receipt_kind in ('trace','budget')
    here=pathlib.Path(__file__).parent
    manifests=json.loads((here/'manifest.json').read_text())
    traces=json.loads((here/'trace-manifest.json').read_text())
    pins=json.loads((here/'non-lfs-digests.json').read_text())
    retention=json.loads((here/'retention-pins.json').read_text())
    assert set(retention)==set(DAYS)
    rows=[];counts={'valid':0,'invalid':0,'jdbc_target':0};nbytes=0;seconds=0
    for day in DAYS:
        raw=(root/(day+'.json')).read_bytes()
        old_raw=(baseline/(day+'.json')).read_bytes()
        d=json.loads(raw)
        old=json.loads(old_raw)
        assert d['day']==day and d['revision']==REV
        validate_volume(d,old,day)
        expected={x['path']:x for x in manifests[day]+manifests['labels']+[traces[day]]}
        assert len(d['files'])==len(expected)
        assert {x['path']:x['size'] for x in d['files']}=={p:x['size'] for p,x in expected.items()}
        for x in d['files']:
            e=expected[x['path']]
            assert x['sha256']==expected_digest(e,pins)
        previous={x['path']:x['sha256'] for x in old['files']}
        assert all(x['sha256']==previous[x['path']] for x in d['files'] if x['path'] in previous)
        assert [r['row_id'] for r in d['rows']]==[r['row_id'] for r in old['rows']]
        for r,o in zip(d['rows'],old['rows']):
            for mode in ('retrospective','causal'):
                m=r['arms'][mode]['M']
                assert m['eligible']==o['arms'][mode]['eligible']
                assert m['full']==o['arms'][mode]['full']
                assert all(m['curve'][str(k)]==o['arms'][mode]['curve'][str(k)] for k in KS)
                for name,a in r['arms'][mode].items():
                    assert name in ('M','T','D','MT','MTD')
                    validate_curve(a,m['full']['total'])
            rows.append((day,r))
        assert d['span_counts']==retention[day]['span_counts']
        assert d['span_counts']['valid']>0
        assert 0<=d['span_counts']['jdbc_target']<=d['span_counts']['valid']
        for k in counts:
            assert type(d['span_counts'][k]) is int and d['span_counts'][k]>=0
            counts[k]+=d['span_counts'][k]
        assert type(d['seconds']) in (int,float) and math.isfinite(d['seconds']) and d['seconds']>=0
        seconds+=d['seconds'];nbytes+=sum(x['size'] for x in d['files'])
        assert hashlib.sha256(old_raw).hexdigest()==retention[day]['telecom_receipt_sha256'], 'frozen baseline receipt mismatch'
        assert hashlib.sha256(raw).hexdigest()==retention[day][receipt_kind+'_receipt_sha256'], 'frozen trace/budget receipt mismatch'
    assert sorted(r['row_id'] for _,r in rows)==list(range(51))
    groups={}
    for group,subset in [('all',rows),('excluding_discovery_day',[(d,r) for d,r in rows if d!='2020_04_11'])]:
        modes={}
        for mode in ('retrospective','causal'):
            variants={}
            for name in ('M','T','D','MT','MTD'):
                entries=[r['arms'][mode][name] for _,r in subset]
                totals={'queries':len(entries),'covered':sum(a['eligible']>0 for a in entries),'full_hit':sum(a['full']['hit'] for a in entries),'full_all':sum(a['full']['all'] for a in entries),'curve':{}}
                for k in KS:
                    c=[a['curve'][str(k)] for a in entries]
                    totals['curve'][str(k)]={'hit':sum(x['hit'] for x in c),'all':sum(x['all'] for x in c),'bytes':sum(x['bytes'] for x in c)}
                variants[name]=totals
            modes[mode]=variants
        groups[group]=modes
    return {'days':len(DAYS),'queries':len(rows),'span_counts':counts,'download_bytes':nbytes,'sum_seconds':seconds,'groups':groups}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=pathlib.Path);p.add_argument('baseline',type=pathlib.Path)
    a=p.parse_args();print(json.dumps(aggregate(a.root,a.baseline),indent=2))
