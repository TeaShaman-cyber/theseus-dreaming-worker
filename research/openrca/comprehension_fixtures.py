"""Frozen synthetic representation-comprehension fixtures for #155."""
import json
from compact import serialize

def metric(c,m,score,peak,*,median=1.5,mad=0.25,ts=1700000000,n=20,w=4,file='metric.csv'):
    return dict(component=c,file=file,metric=m,score=score,baseline_n=n,window_n=w,
                median=median,mad=mad,peak_time=ts,peak_value=peak)

def flat(c,*metrics):
    return dict(component=c,metrics=list(metrics))

def fused(c,*sources):
    return dict(component=c,ranks={k:r for k,r,_ in sources},
                evidence={k:list(ms) for k,_,ms in sources})

def q(i,text,selector,gold):
    return dict(id=f'q{i}',text=text,selector=selector,gold=gold)

def field(c,m,k,source=None):
    return ('field',c,source,m,k)

def cases():
    a='api-a';b='api-a2';c='db'
    x='edge';y='edge-old'
    return [
        dict(id='flat-binding',cards=[
            flat(a,metric(a,'cpu',8.5,91.25,median=17.5),metric(a,'latency',2.2,44)),
            flat(b,metric(b,'cpu',9.5,72),metric(b,'latency',3.3,103.75)),
            flat(c,metric(c,'cpu',7.0,87),metric(c,'disk',1.25,19)),
        ],questions=[
            q(1,'What is the median of cpu on api-a?',field(a,'cpu','median'),17.5),
            q(2,'What is the peak_value of latency on api-a2?',field(b,'latency','peak_value'),103.75),
            q(3,'Which component has the greater cpu score: api-a or api-a2?',('max',field(a,'cpu','score'),field(b,'cpu','score')),b),
            q(4,'What is the score of disk on api-a?',field(a,'disk','score'),None)]),
        dict(id='numeric-decoys',cards=[
            flat(x,metric(x,'requests',2.5,-7.125,median=0.0,ts=1700000037,n=19,w=3),
                 metric(x,'requests_error',8.25,4.0,median=-1.25,ts=1700000099,n=21,w=5)),
            flat(y,metric(y,'requests',2.5,99.0,median=3.0,ts=1700000011,n=42,w=2)),
            flat('cache',metric('cache','requests',1.75,8,median=6)),
        ],questions=[
            q(1,'What is peak_value for requests, not requests_error, on edge?',field(x,'requests','peak_value'),-7.125),
            q(2,'What is median for requests on edge?',field(x,'requests','median'),0.0),
            q(3,'What is peak_time for requests_error on edge?',field(x,'requests_error','peak_time'),1700000099),
            q(4,'What is window_n for requests on edge-old?',field(y,'requests','window_n'),2)]),
        dict(id='fused-sources',cards=[
            fused(a,('M',3,[metric(a,'latency',7.5,23,file='metric_app.csv')]),
                    ('T',1,[metric(a,'latency',2.5,61,file='trace_source')])),
            fused(b,('M',1,[metric(b,'latency',9.5,100,file='metric_app.csv')]),
                    ('D',2,[metric(b,'latency',4.5,42,file='jdbc_target')])),
            fused(c,('T',2,[metric(c,'latency',6.25,11,file='trace_source')])),
        ],questions=[
            q(1,'What is the T rank for api-a?',('rank',a,'T'),1),
            q(2,'What is peak_value of latency in source T for api-a?',field(a,'latency','peak_value','T'),61),
            q(3,'What is score of latency in source M for api-a?',field(a,'latency','score','M'),7.5),
            q(4,'What is the T rank of api-a2?',('rank',b,'T'),None)]),
        dict(id='fused-order',cards=[
            fused('db-b',('D',1,[metric('db-b','duration',8.75,22,ts=1700000088,file='jdbc_target')]),
                         ('T',3,[metric('db-b','duration',2.75,19,ts=1700000055,file='trace_source')])),
            fused('db-a',('T',1,[metric('db-a','duration',6.0,41,ts=1700000011,file='trace_source')]),
                         ('D',2,[metric('db-a','duration',3.0,39,ts=1700000099,file='jdbc_target')])),
            fused('api',('M',1,[metric('api','duration',9.0,80,n=31,file='metric_app.csv')])),
        ],questions=[
            q(1,'Which component comes first in the packet, ignoring ranks?',('first',),'db-b'),
            q(2,'Which has the later D duration peak_time: db-b or db-a?',('max',field('db-b','duration','peak_time','D'),field('db-a','duration','peak_time','D')),'db-a'),
            q(3,'What is the D rank for db-a?',('rank','db-a','D'),2),
            q(4,'What is baseline_n of duration in source M for api?',field('api','duration','baseline_n','M'),31)]),
        dict(id='singleton',cards=[flat('solo',metric('solo','cpu',0.0,-0.0,median=-2.0,n=8,w=1))],questions=[
            q(1,'How many component cards are present?',('count',),1),
            q(2,'What is the cpu median on solo?',field('solo','cpu','median'),-2.0),
            q(3,'What is the cpu score on solo?',field('solo','cpu','score'),0.0),
            q(4,'What is the score of cpu on solo-2?',field('solo-2','cpu','score'),None)]),
        dict(id='empty',cards=[],questions=[
            q(1,'How many component cards are present?',('count',),0),
            q(2,'What is the first component in the packet?',('first',),None),
            q(3,'What is the cpu peak_value of api-a?',field(a,'cpu','peak_value'),None),
            q(4,'What is the T rank of db?',('rank',c,'T'),None)]),
    ]

def oracle(case):
    cards=case['cards']
    by_component={c['component']:c for c in cards}
    def eval_selector(s):
        op,*args=s
        if op=='count':return len(cards)
        if op=='first':return cards[0]['component'] if cards else None
        if op=='max':
            a,b=args
            av,bv=eval_selector(a),eval_selector(b)
            if av is None or bv is None or av==bv:return None
            return a[1] if av>bv else b[1]
        card=by_component.get(args[0],{})
        if op=='rank':return card.get('ranks',{}).get(args[1])
        if op!='field':raise ValueError(op)
        _,source,name,key=args
        rows=card.get('metrics',[]) if source is None else card.get('evidence',{}).get(source,[])
        matches=[row[key] for row in rows if row['metric']==name]
        if len(matches)>1:raise ValueError('ambiguous oracle')
        return matches[0] if matches else None
    return {q['id']:eval_selector(q['selector']) for q in case['questions']}

def freeze():
    out=[]
    for case in cases():
        gold={q['id']:q['gold'] for q in case['questions']}
        if oracle(case)!=gold:raise ValueError('manual gold disagreement')
        out.append(dict(id=case['id'],questions=[{k:q[k] for k in ('id','text')} for q in case['questions']],
                        gold=gold,verbose=serialize(case['cards'],False),compact=serialize(case['cards'],True)))
    return out

if __name__=='__main__':
    print(json.dumps(freeze(),indent=2,allow_nan=False))
