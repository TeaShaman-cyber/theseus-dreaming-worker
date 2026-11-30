"""Recompute aggregate from archived daily summaries; no network."""
import json, pathlib, hashlib, math
root=pathlib.Path(__file__).resolve().parent
manifest=json.loads((root.parent.parent/'openrca/manifest.json').read_text())
aggregate=json.loads((root/'aggregate.json').read_text())
pins=json.loads((root.parent.parent/'openrca/non-lfs-digests.json').read_text())
assert aggregate['run']==46293736401
assert aggregate['executed_sha']=='d115f7c176b5b960d98cd94a2e29719dc5bec7bf'
days=sorted(k for k in manifest if k!='labels')
# Series counts independently read back from frozen archive commit 0ad29d7f4f96f3c38c9d909d1ce20dad7d1884f8
series_pins={'2020_04_11': 2060, '2020_05_22': 1652, '2020_05_23': 2060, '2020_05_24': 2063, '2020_05_25': 2060, '2020_05_26': 2060, '2020_05_27': 2060, '2020_05_28': 2073, '2020_05_29': 2047, '2020_05_30': 2060, '2020_05_31': 2060}
assert set(series_pins)==set(days)
retention=json.loads((root.parent.parent/'openrca/retention-pins.json').read_text())
assert set(retention)==set(days)
# Exact row membership independently read from the same frozen metric commit.
row_pins={
    '2020_04_11': [0, 1, 2, 3, 4, 5],
    '2020_05_22': [6, 7, 8, 9],
    '2020_05_23': [10, 11, 12, 13, 14, 15],
    '2020_05_24': [16, 17, 18],
    '2020_05_25': [19, 20, 21],
    '2020_05_26': [22, 23, 24, 25, 26, 27, 28],
    '2020_05_27': [29, 30, 31, 32, 33, 34, 35, 36],
    '2020_05_28': [37, 38],
    '2020_05_29': [39, 40, 41],
    '2020_05_30': [42, 43, 44, 45, 46],
    '2020_05_31': [47, 48, 49, 50],
}
assert set(row_pins)==set(days)
rows=[]
values=download_bytes=0
seconds=0
for day in days:
    raw=(root/(day+'.json')).read_bytes()
    d=json.loads(raw)
    assert d['day']==day
    assert d['revision']=='07714872ea2cec77c13f9dec17a688e9df9621d1'
    expected={x['path']:x for x in manifest[day]+manifest['labels']}
    assert len(d['files'])==len(expected)
    assert {x['path']:x['size'] for x in d['files']}=={k:x['size'] for k,x in expected.items()}
    for x in d['files']:
        e=expected[x['path']]
        if e.get('lfs'):assert x['sha256']==e['lfs']['oid']
        else:
            pin=pins[x['path']]
            assert pin['oid']==e['oid'] and pin['size']==e['size']
            assert x['sha256']==pin['sha256']
        assert len(bytes.fromhex(x['sha256']))==32
    row_ids=[r['row_id'] for r in d['rows']]
    assert all(type(i) is int for i in row_ids)
    assert sorted(row_ids)==row_pins[day]
    for row in d['rows']:
        for arm in row['arms'].values():
            total=row['gold_components']; eligible=arm['eligible']; full=arm['full']
            assert type(total) is int and total>0
            assert type(eligible) is int and eligible>=0 and arm['covered']==bool(eligible)
            assert type(full['total']) is int and full['total']==total
            assert type(full['hit']) is int and 0<=full['hit']<=min(total,eligible)
            assert type(full['all']) is bool and full['all']==(full['hit']==total)
            expected_budgets={1,3,10,20,50}|({eligible} if eligible else set())
            assert set(arm['curve'])==set(map(str,expected_budgets))
            last_hit,last_bytes,last_n=0,2,0
            for k,point in sorted(arm['curve'].items(),key=lambda kv:int(kv[0])):
                assert type(point['total']) is int and point['total']==total
                assert type(point['all']) is bool and point['all']==(point['hit']==total)
                assert type(point['hit']) is int and last_hit<=point['hit']<=min(int(k),full['hit'])
                assert type(point['bytes']) is int and point['bytes']>=last_bytes
                if int(k)>=eligible:assert point['hit']==full['hit']
                n=min(int(k),eligible)
                if n==last_n:assert point['bytes']==last_bytes and point['hit']==last_hit
                if n>last_n:assert point['bytes']>last_bytes
                last_hit,last_bytes,last_n=point['hit'],point['bytes'],n
    rows.extend((day,r) for r in d['rows'])
    expected_counts={pathlib.Path(x['path']).name for x in manifest[day]}
    assert set(d['counts'])==expected_counts
    derived=0
    for name,count in d['counts'].items():
        assert type(count['rows']) is int and count['rows']>=0
        attempted=count['rows']*(4 if name=='metric_app.csv' else 1)
        invalid=count['invalid_values']
        assert type(invalid) is int and 0<=invalid<=attempted
        derived+=attempted-invalid
    assert type(d['metric_values']) is int and d['metric_values']==derived
    assert type(d['series']) is int and d['series']>=0 and d['series']==series_pins[day]
    values+=derived
    download_bytes+=sum(x['size'] for x in d['files'])
    assert type(d['seconds']) in (int,float) and math.isfinite(d['seconds']) and d['seconds']>=0
    seconds+=d['seconds']
    assert hashlib.sha256(raw).hexdigest()==retention[day]['telecom_receipt_sha256'], 'frozen metric receipt mismatch'
assert sorted(r['row_id'] for _,r in rows)==list(range(51))
assert (aggregate['days'],aggregate['queries'],aggregate['metric_values'],aggregate['download_bytes_including_repeated_labels'],aggregate['sum_seconds'])==(len(days),len(rows),values,download_bytes,seconds)
for group,rs in [('all',rows),('excluding_discovery_day',[(d,r) for d,r in rows if d!='2020_04_11'])]:
    for mode in ['retrospective','causal']:
        a=[r['arms'][mode] for _,r in rs]
        expected={'queries':len(a),'covered':sum(x['covered'] for x in a),'components':sum(x['full']['total'] for x in a),'full_hit':sum(x['full']['hit'] for x in a),'full_all':sum(x['full']['all'] for x in a),'curve':{}}
        for k in [1,3,10,20,50]:
            c=[x['curve'][str(k)] for x in a]
            assert all(0<=z['hit']<=z['total'] and z['all']==(z['hit']==z['total']) for z in c)
            expected['curve'][str(k)]={'hit':sum(z['hit'] for z in c),'all_queries':sum(z['all'] for z in c),'bytes':sum(z['bytes'] for z in c)}
        assert aggregate['groups'][group][mode]==expected
print('verified 11 daily summaries and 51 distinct rows; aggregate matches')
