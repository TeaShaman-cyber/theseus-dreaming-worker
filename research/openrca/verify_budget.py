"""Replay exact fixed-byte result from checked aggregate receipts, not raw telemetry."""
import argparse, json, pathlib
from batch import DAYS, KS
from budget import BUDGETS,bounds
from verify_trace import aggregate

def verify(root, previous, baseline):
    trace=aggregate(root,baseline)
    rows=[]
    for day in DAYS:
        current=json.loads((root/(day+'.json')).read_text())
        old=json.loads((previous/(day+'.json')).read_text())
        for key in ('day','revision','files','span_counts','bucket_counts','series_counts'):
            assert current[key]==old[key],(day,key)
        assert len(current['rows'])==len(old['rows'])
        for row,prior in zip(current['rows'],old['rows']):
            assert row['row_id']==prior['row_id']
            for mode in ('retrospective','causal'):
                assert set(row['arms'][mode])==set(prior['arms'][mode])
                for name,arm in row['arms'][mode].items():
                    old_arm=prior['arms'][mode][name]
                    assert {k:v for k,v in arm.items() if k!='budget_curve'}==old_arm
                    assert set(arm['budget_curve'])=={str(b) for b in BUDGETS}
                    last_cards=last_hit=last_bytes=0
                    for budget in BUDGETS:
                        v=arm['budget_curve'][str(budget)]
                        assert all(type(v[k]) is int for k in ('cards','hit','total','bytes'))
                        assert type(v['all']) is bool
                        lo,hi=bounds(old_arm,budget)
                        assert lo<=v['hit']<=hi
                        assert v['total']==arm['full']['total']
                        assert v['all']==(v['hit']==v['total'])
                        assert last_cards<=v['cards']<=arm['eligible']
                        assert last_hit<=v['hit']<=arm['full']['hit']
                        assert max(2,last_bytes)<=v['bytes']<=budget
                        for k in KS:
                            point=old_arm['curve'][str(k)]
                            if point['bytes']<=budget:assert v['cards']>=min(k,arm['eligible'])
                            else:assert v['cards']<min(k,arm['eligible'])
                        if last_bytes and v['cards']==last_cards:
                            assert v['bytes']==last_bytes and v['hit']==last_hit
                        last_cards,last_hit,last_bytes=v['cards'],v['hit'],v['bytes']
            rows.append((day,row))
    assert sorted(r['row_id'] for _,r in rows)==list(range(51))
    groups={}
    for group,subset in [('all',rows),('excluding_discovery_day',[(d,r) for d,r in rows if d!='2020_04_11'])]:
        modes={}
        for mode in ('retrospective','causal'):
            variants={}
            for name in ('M','T','D','MT','MTD'):
                entries=[r['arms'][mode][name] for _,r in subset]
                totals={}
                for budget in BUDGETS:
                    c=[a['budget_curve'][str(budget)] for a in entries]
                    pairs=[bounds(a,budget) for a in entries]
                    totals[str(budget)]={'hit':sum(x['hit'] for x in c),'all':sum(x['all'] for x in c),
                        'bytes':sum(x['bytes'] for x in c),'cards':sum(x['cards'] for x in c),
                        'lower':sum(x[0] for x in pairs),'upper':sum(x[1] for x in pairs)}
                variants[name]=totals
            modes[mode]=variants
        groups[group]=modes
    return {'days':trace['days'],'queries':trace['queries'],'span_counts':trace['span_counts'],'download_bytes':trace['download_bytes'],'sum_seconds':trace['sum_seconds'],'groups':groups}

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('root','previous','baseline'):p.add_argument(name,type=pathlib.Path)
    a=p.parse_args()
    print(json.dumps(verify(a.root,a.previous,a.baseline),indent=2))
