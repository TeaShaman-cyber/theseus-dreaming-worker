"""Independent metric/trace evidence-retention comparison, not an RCA diagnosis."""
import argparse, collections, csv, json, math, pathlib, shutil, tempfile, time
from batch import DAYS, KS, REV, download, load_series, recall, ranked_curve, windows_for
from slice import card
from budget import BUDGETS, prefix, encoded_size
from compact import measure
from scratch import scratch_file, write_new

def aggregate_spans(rows):
    source=collections.defaultdict(lambda:[0,0.,0])
    target=collections.defaultdict(lambda:[0,0.,0])
    stats=collections.Counter(valid=0,invalid=0,jdbc_target=0)
    def update(table,key,elapsed,failed):
        a=table[key]; a[0]+=1; a[1]+=elapsed; a[2]+=failed
    for row in rows:
        try:
            elapsed=float(row['elapsedTime'])
            stamp=int(row['startTime'])
            typ=row['callType']; component=row['cmdb_id']; success=row['success']
            if not math.isfinite(elapsed) or elapsed<0 or stamp<0 or not component or not typ or success not in ('True','False'):
                raise ValueError('unsupported span')
        except (ValueError,TypeError,KeyError):
            stats['invalid']+=1;continue
        bucket=stamp//60000*60000
        failed=success=='False'
        update(source,(component,typ,bucket),elapsed,failed)
        stats['valid']+=1
        if typ=='JDBC' and row.get('dsName'):
            update(target,(row['dsName'],typ,bucket),elapsed,failed)
            stats['jdbc_target']+=1
    return dict(source),dict(target),dict(stats)

def trace_series(buckets,kind):
    series=collections.defaultdict(list)
    for (component,typ,stamp),(n,elapsed,failures) in sorted(buckets.items()):
        for metric,value in [('count',float(n)),('mean_elapsed',elapsed/n),('failure_fraction',failures/n)]:
            series[(kind,component,typ+'.'+metric)].append((stamp,value))
    return series

def fuse(rankings):
    combined={}
    for arm,ranks in rankings.items():
        for i,row in enumerate(ranks,1):
            entry=combined.setdefault(row['component'],{'component':row['component'],'ranks':{},'evidence':{}})
            entry['ranks'][arm]=i
            entry['evidence'][arm]=row['metrics']
    return sorted(combined.values(),key=lambda x:(-sum(1/(10+i) for i in x['ranks'].values()),x['component']))

def cards_for(series,start,end,causal):
    cards=[]
    for (file,component,metric),pts in series.items():
        c=card(pts,start,end,causal)
        if c is not None:cards.append(dict(file=file,component=component,metric=metric,**c))
    return ranked_curve(cards)

def run(day,out,tokenizer_path=None):
    out=scratch_file("summary.json",out)
    count=None
    tokenizer_info=None
    if tokenizer_path is not None:
        import hashlib, tokenizers
        from tokenizer_setup import REV as TOKEN_REV, OID, verify_bytes
        b=scratch_file("tokenizer.json",tokenizer_path).read_bytes()
        verify_bytes(b)
        tokenizer=tokenizers.Tokenizer.from_str(b.decode('utf-8'))
        count=lambda text:len(tokenizer.encode(text,add_special_tokens=False).ids)
        tokenizer_info=dict(revision=TOKEN_REV,oid=OID,sha256=hashlib.sha256(b).hexdigest(),library=tokenizers.__version__)
    begin=time.monotonic()
    root=pathlib.Path(__file__).parent
    manifest=json.loads((root/'manifest.json').read_text())
    trace=json.loads((root/'trace-manifest.json').read_text())[day]
    items=manifest[day]+manifest['labels']+[trace]
    size=sum(i['size'] for i in items)
    if size>2_000_000_000:raise ValueError('daily byte cap exceeded')
    with tempfile.TemporaryDirectory(prefix='openrca-trace-') as td:
        scratch=pathlib.Path(td)
        if shutil.disk_usage(scratch).free<size*3+1024**3:raise ValueError('insufficient scratch')
        files=[download(item,scratch) for item in items]
        metrics,counts=load_series(scratch)
        with (scratch/'trace_span.csv').open() as f:
            reader=csv.DictReader(f)
            if not {'callType','startTime','elapsedTime','success','cmdb_id','dsName'}<=set(reader.fieldnames or []):
                raise ValueError('unsupported trace schema')
            source,target,stats=aggregate_spans(reader)
        if not stats['valid']:raise ValueError('no valid spans')
        series={'M':metrics,'T':trace_series(source,'trace_source'),'D':trace_series(target,'jdbc_target')}
        with (scratch/'query.csv').open() as f:windows=windows_for(list(csv.DictReader(f)),day)
        predictions=[]
        for i,start,end in windows:
            arms={}
            for mode in ('retrospective','causal'):
                ranks={k:cards_for(v,start,end,mode=='causal') for k,v in series.items()}
                arms[mode]={**ranks,'MT':fuse({k:ranks[k] for k in ('M','T')}),'MTD':fuse(ranks)}
            predictions.append((i,start,end,arms))
        with (scratch/'record.csv').open() as f:gold=list(csv.DictReader(f))
        rows=[]
        for i,start,end,arms in predictions:
            expected={r['component'] for r in gold if start<=int(r['timestamp'])*1000<end}
            if not expected:raise ValueError('unlabeled query')
            result={}
            for mode,variants in arms.items():
                result[mode]={}
                for name,cards in variants.items():
                    names=[x['component'] for x in cards]
                    result[mode][name]={'eligible':len(names),'full':recall(names,expected,len(names)),
                        'curve':{str(k):{**recall(names,expected,k),'bytes':len(json.dumps(cards[:k],separators=(',',':'),allow_nan=False).encode())} for k in KS}}
                    budget_curve={}
                    for limit in BUDGETS:
                        selected=prefix(cards,limit)
                        used=encoded_size(selected)
                        assert used<=limit
                        assert len(selected)==len(cards) or encoded_size(cards[:len(selected)+1])>limit
                        budget_curve[str(limit)]={**recall(names,expected,len(selected)),'bytes':used,'cards':len(selected)}
                    result[mode][name]['budget_curve']=budget_curve
                    if count is not None:
                        measured=measure(cards,count)
                        for arm in measured.values():
                            for v in arm['curve'].values():
                                v.update(recall(names,expected,v['cards']))
                        result[mode][name]['token_curve']=measured
            rows.append({'row_id':i,'arms':result})
        output={'day':day,'revision':REV,'files':files,'span_counts':stats,'bucket_counts':{'source':len(source),'target':len(target)},'series_counts':{k:len(v) for k,v in series.items()},'rows':rows,'seconds':time.monotonic()-begin}
    if tokenizer_info is not None:output['tokenizer']=tokenizer_info
    write_new(out,(json.dumps(output,indent=2,allow_nan=False)+'\n').encode())
    print(day,stats,'queries',len(rows),'seconds',round(output['seconds'],2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--day',choices=DAYS,required=True);p.add_argument('--out',type=pathlib.Path,required=True)
    p.add_argument('--tokenizer',type=pathlib.Path)
    a=p.parse_args();run(a.day,a.out,a.tokenizer)
