"""Recompute aggregate from archived daily summaries; no network."""
import json, pathlib, hashlib
root=pathlib.Path(__file__).resolve().parent
manifest=json.loads((root.parent.parent/'openrca/manifest.json').read_text())
aggregate=json.loads((root/'aggregate.json').read_text())
assert aggregate['run']==46293736401
assert aggregate['executed_sha']=='d115f7c176b5b960d98cd94a2e29719dc5bec7bf'
days=sorted(k for k in manifest if k!='labels')
rows=[]
values=download_bytes=0
seconds=0
for day in days:
    d=json.loads((root/(day+'.json')).read_text())
    assert d['day']==day
    assert d['revision']=='07714872ea2cec77c13f9dec17a688e9df9621d1'
    expected={x['path']:x for x in manifest[day]+manifest['labels']}
    assert len(d['files'])==len(expected)
    assert {x['path']:x['size'] for x in d['files']}=={k:x['size'] for k,x in expected.items()}
    for x in d['files']:
        e=expected[x['path']]
        if e.get('lfs'):assert x['sha256']==e['lfs']['oid']
        assert len(bytes.fromhex(x['sha256']))==32
    rows.extend((day,r) for r in d['rows'])
    values+=d['metric_values']
    download_bytes+=sum(x['size'] for x in d['files'])
    seconds+=d['seconds']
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
