"""Verify token-budget receipts against the frozen previous byte experiment."""
import argparse, hashlib, json, pathlib
from compact import TOKEN_LIMITS
from batch import DAYS, KS
from tokenizer_setup import REV, OID

def validate_token(arm):
    assert set(arm['token_curve'])=={'compact','verbose'}
    for rep in arm['token_curve'].values():
        assert set(rep['curve'])=={str(b) for b in TOKEN_LIMITS}
        assert type(rep['full_tokens']) is int and rep['full_tokens']>0
        assert type(rep['top10_tokens']) is int and rep['top10_tokens']>0
        prev_n=prev_hit=0
        prev_tokens=None
        for b in TOKEN_LIMITS:
            v=rep['curve'][str(b)]
            assert all(type(v[k]) is int for k in ('tokens','cards','hit','total'))
            assert type(v['all']) is bool
            assert 0<v['tokens']<=b and prev_n<=v['cards']<=arm['eligible']
            assert prev_hit<=v['hit']<=min(v['cards'],arm['full']['hit'])
            assert v['total']==arm['full']['total'] and v['all']==(v['hit']==v['total'])
            for k in KS:
                n=min(k,arm['eligible']); hit=arm['curve'][str(k)]['hit']
                if n<=v['cards']:assert hit<=v['hit']
                if n>=v['cards']:assert hit>=v['hit']
            if v['cards']+1==arm['eligible']:assert rep['full_tokens']>b
            if v['cards']+1==min(10,arm['eligible']):assert rep['top10_tokens']>b
            if v['cards']==arm['eligible']:assert v['tokens']==rep['full_tokens'] and v['hit']==arm['full']['hit']
            if v['cards']==min(10,arm['eligible']):assert v['tokens']==rep['top10_tokens']
            if prev_tokens is not None and v['cards']==prev_n:
                assert v['tokens']==prev_tokens and v['hit']==prev_hit
            prev_n,prev_hit,prev_tokens=v['cards'],v['hit'],v['tokens']

def verify(root,previous):
    rows=[];info=None;seconds=0
    pins=json.loads(pathlib.Path(__file__).with_name('token-receipt-pins.json').read_text())
    assert set(pins)=={day+'.json' for day in DAYS}
    for day in DAYS:
        raw=(root/(day+'.json')).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==pins[day+'.json'], 'frozen token receipt digest mismatch'
        d=json.loads(raw)
        old=json.loads((previous/(day+'.json')).read_text())
        t=d['tokenizer']
        assert t['revision']==REV and t['oid']==OID and t['library']=='0.22.2'
        assert t['sha256']=='c0382117ea329cdf097041132f6d735924b697924d6f6fc3945713e96ce87539'
        if info is None:info=t
        assert info==t
        for k in ('day','revision','files','span_counts','bucket_counts','series_counts'):assert d[k]==old[k]
        assert len(d['rows'])==len(old['rows'])
        for r,o in zip(d['rows'],old['rows']):
            assert r['row_id']==o['row_id']
            for mode in ('retrospective','causal'):
                assert set(r['arms'][mode])==set(o['arms'][mode])
                for name,arm in r['arms'][mode].items():
                    assert {k:v for k,v in arm.items() if k!='token_curve'}==o['arms'][mode][name]
                    validate_token(arm)
            rows.append((day,r))
        seconds+=d['seconds']
    assert sorted(r['row_id'] for _,r in rows)==list(range(51))
    groups={}
    for group,subset in [('all',rows),('excluding_discovery_day',[(d,r) for d,r in rows if d!='2020_04_11'])]:
        groups[group]={}
        for mode in ('retrospective','causal'):
            modes={}
            for name in ('M','T','D','MT','MTD'):
                arms={}
                for rep in ('verbose','compact'):
                    a=[r['arms'][mode][name]['token_curve'][rep] for _,r in subset]
                    arms[rep]={'full_tokens':sum(x['full_tokens'] for x in a),'top10_tokens':sum(x['top10_tokens'] for x in a),
                      'curve':{str(b):{k:sum(x['curve'][str(b)][k] for x in a) for k in ('hit','all','tokens','cards')} for b in TOKEN_LIMITS}}
                modes[name]=arms
            groups[group][mode]=modes
    return {'days':len(DAYS),'queries':len(rows),'tokenizer':info,'sum_seconds':seconds,'groups':groups}
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('root',type=pathlib.Path);p.add_argument('previous',type=pathlib.Path)
    a=p.parse_args();print(json.dumps(verify(a.root,a.previous),indent=2))
