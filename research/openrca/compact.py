"""Lossless columnar serialization of the frozen research cards."""
import json
FIELDS=('file','metric','score','baseline_n','window_n','median','mad','peak_time','peak_value')
TOKEN_LIMITS=(256,512,1024,2048,4096)

def pack(cards):
    def metrics(rows,component):
        result=[]
        for r in rows:
            if set(r)!=set(FIELDS)|{'component'} or r['component']!=component:
                raise ValueError('unsupported metric schema')
            result.append([r[k] for k in FIELDS])
        return result
    rows=[]
    for c in cards:
        component=c['component']
        if set(c)=={'component','metrics'}:
            rows.append([component,metrics(c['metrics'],component)])
        elif set(c)=={'component','ranks','evidence'} and c['ranks'].keys()==c['evidence'].keys():
            rows.append([component,[[k,v,metrics(c['evidence'][k],component)] for k,v in c['ranks'].items()]])
        else:raise ValueError('unsupported card schema')
    fused=bool(cards and 'ranks' in cards[0])
    if any(('ranks' in c)!=fused for c in cards):raise ValueError('mixed schemas')
    return {'card_columns':['component','sources' if fused else 'metrics'],
            **({'source_columns':['source','rank','metrics']} if fused else {}),
            'metric_columns':list(FIELDS),'cards':rows}

def unpack(packet):
    def metrics(rows,component):
        return [dict(zip(packet['metric_columns'],r,strict=True),component=component) for r in rows]
    out=[]
    for component,rows in packet['cards']:
        if 'source_columns' in packet:
            out.append(dict(component=component,ranks={k:v for k,v,_ in rows},evidence={k:metrics(ms,component) for k,_,ms in rows}))
        else:out.append(dict(component=component,metrics=metrics(rows,component)))
    return out

def serialize(cards,compact):
    packet=pack(cards) if compact else cards
    wire=json.dumps(packet,separators=(',',':'),allow_nan=False)
    if compact:
        assert json.dumps(unpack(json.loads(wire)),sort_keys=True,allow_nan=False)==json.dumps(cards,sort_keys=True,allow_nan=False)
    return wire

def token_curve(cards,compact,count,limits=TOKEN_LIMITS):
    sizes=[count(serialize(cards[:i],compact)) for i in range(len(cards)+1)]
    result={}
    for limit in limits:
        if sizes[0]>limit:raise ValueError('schema exceeds budget')
        n=0
        for i,size in enumerate(sizes[1:],1):
            if size>limit:break
            n=i
        result[str(limit)]={'cards':n,'tokens':sizes[n]}
    return result

def measure(cards,count):
    return {name:{'full_tokens':count(serialize(cards,mode)),
                  'top10_tokens':count(serialize(cards[:10],mode)),
                  'curve':token_curve(cards,mode,count)}
            for name,mode in [('verbose',False),('compact',True)]}
