"""Aggregate verified daily trace receipts, checking exact parity with frozen metric arm."""
import argparse, json, pathlib, math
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
    last_hit,last_bytes=0,2
    for k in KS:
        p=arm['curve'][str(k)]
        point(p)
        assert last_hit<=p['hit']<=min(k,arm['full']['hit'])
        assert type(p['bytes']) is int and p['bytes']>=last_bytes
        if not eligible:assert p['bytes']==2
        if eligible<=k:assert p['hit']==arm['full']['hit']
        last_hit,last_bytes=p['hit'],p['bytes']

def aggregate(root,baseline):
    here=pathlib.Path(__file__).parent
    manifests=json.loads((here/'manifest.json').read_text())
    traces=json.loads((here/'trace-manifest.json').read_text())
    pins=json.loads((here/'non-lfs-digests.json').read_text())
    rows=[];counts={'valid':0,'invalid':0,'jdbc_target':0};nbytes=0;seconds=0
    for day in DAYS:
        d=json.loads((root/(day+'.json')).read_text())
        old=json.loads((baseline/(day+'.json')).read_text())
        assert d['day']==day and d['revision']==REV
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
        assert d['span_counts']['valid']>0
        assert 0<=d['span_counts']['jdbc_target']<=d['span_counts']['valid']
        for k in counts:
            assert type(d['span_counts'][k]) is int and d['span_counts'][k]>=0
            counts[k]+=d['span_counts'][k]
        assert type(d['seconds']) in (int,float) and math.isfinite(d['seconds']) and d['seconds']>=0
        seconds+=d['seconds'];nbytes+=sum(x['size'] for x in d['files'])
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
