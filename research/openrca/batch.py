"""Pinned, bounded OpenRCA metric replay; no raw data in result artifacts."""
import argparse, collections, csv, datetime, hashlib, json, math, pathlib, re, shutil, tempfile, time, urllib.request
from slice import card, rank, TZ
from scratch import scratch_file, write_new

REV='07714872ea2cec77c13f9dec17a688e9df9621d1'
BASE='https://huggingface.co/datasets/tracer-cloud/opensre/resolve/'+REV+'/'
DAYS=['2020_04_11']+['2020_05_%02d'%i for i in range(22,32)]
KS=(1,3,10,20,50)
def windows_for(rows,day):
    target=datetime.date.fromisoformat(day.replace('_','-'))
    windows=[]
    for i,row in enumerate(rows):
        dates=re.findall(r'[A-Z][a-z]+ \d{1,2}, 2020',row['instruction'])
        times=re.findall(r'\b\d\d:\d\d\b',row['instruction'])
        if len(dates)!=1 or len(times)!=2:raise ValueError('unsupported query form')
        if datetime.datetime.strptime(dates[0],'%B %d, %Y').date()!=target:continue
        start,end=[int(datetime.datetime.combine(target,datetime.time.fromisoformat(t),TZ).timestamp()*1000) for t in times]
        if end<=start:raise ValueError('unsupported time window')
        windows.append((i,start,end))
    return windows
def recall(names,gold,k):
    if not gold:raise ValueError('missing label')
    hit=len(set(names[:k])&gold)
    return {'hit':hit,'total':len(gold),'all':hit==len(gold)}
def ranked_curve(rows):
    groups=collections.defaultdict(list)
    for row in rows:groups[row['component']].append(row)
    for v in groups.values():v.sort(key=lambda r:(-r['score'],r['file'],r['metric']))
    result=[dict(component=k,metrics=v[:2]) for k,v in sorted(groups.items(),key=lambda kv:(-kv[1][0]['score'],kv[0]))]
    assert result[:10]==rank(rows)
    return result
def expected_digest(item,pins):
    if item.get('lfs'):
        pin=item['lfs']
        if pin['size']!=item['size']:raise ValueError('LFS size mismatch')
        digest=pin['oid']
    else:
        pin=pins.get(item['path'])
        if not pin or pin['oid']!=item['oid'] or pin['size']!=item['size']:
            raise ValueError('missing or mismatched independently verified blob pin')
        digest=pin['sha256']
    if not re.fullmatch('[a-f0-9]{64}',digest):raise ValueError('invalid SHA256 pin')
    return digest

def download(item,root):
    path=root/pathlib.Path(item['path']).name
    h=hashlib.sha256()
    pins=json.loads(pathlib.Path(__file__).with_name('non-lfs-digests.json').read_text())
    digest=expected_digest(item,pins)
    n=0
    with urllib.request.urlopen(BASE+item['path'],timeout=60) as r,path.open('xb') as f:
        while b:=r.read(1024*1024):
            n+=len(b)
            if n>item['size']:raise ValueError('size overrun')
            h.update(b);f.write(b)
    if n!=item['size']:raise ValueError('truncated file')
    if h.hexdigest()!=digest:raise ValueError('SHA256 mismatch')
    return {'path':item['path'],'size':n,'sha256':h.hexdigest()}
def load_series(root):
    series=collections.defaultdict(list);counts={}
    for f in sorted(root.glob('metric*.csv')):
        n=bad=0
        with f.open() as h:
            for r in csv.DictReader(h):
                n+=1
                if 'startTime' in r:
                    component=r['serviceName'];t=int(r['startTime'])
                    values={k:r[k] for k in ('avg_time','num','succee_num','succee_rate')}
                else:
                    component=r['cmdb_id'];t=int(r['timestamp']);values={r['name']:r['value']}
                for metric,raw in values.items():
                    try:v=float(raw)
                    except ValueError:bad+=1;continue
                    if not math.isfinite(v):bad+=1;continue
                    series[(f.name,component,metric)].append((t,v))
        counts[f.name]={'rows':n,'invalid_values':bad}
    return series,counts
def run(day,out):
    out=scratch_file("summary.json",out)
    begin=time.monotonic()
    manifest=json.loads(pathlib.Path(__file__).with_name('manifest.json').read_text())
    items=manifest[day]+manifest['labels']
    total=sum(x['size'] for x in items)
    if total>512_000_000:raise ValueError('daily byte cap exceeded')
    with tempfile.TemporaryDirectory(prefix='openrca-day-') as td:
        root=pathlib.Path(td)
        if shutil.disk_usage(root).free<total*3+1024**3:raise ValueError('insufficient scratch')
        files=[download(x,root) for x in items]
        series,counts=load_series(root)
        with (root/'query.csv').open() as f:windows=windows_for(list(csv.DictReader(f)),day)
        predictions=[]
        for i,start,end in windows:
            arms={}
            for mode in ('retrospective','causal'):
                cards=[]
                for (file,component,metric),pts in series.items():
                    c=card(pts,start,end,mode=='causal')
                    if c is not None:cards.append(dict(file=file,component=component,metric=metric,**c))
                ranks=ranked_curve(cards)
                arms[mode]=ranks
            predictions.append((i,start,end,arms))
        # Ground truth is read only after all rankings are frozen.
        with (root/'record.csv').open() as f:gold=list(csv.DictReader(f))
        rows=[]
        for i,start,end,arms in predictions:
            expected={r['component'] for r in gold if start<=int(r['timestamp'])*1000<end}
            if not expected:raise ValueError('unlabeled query window')
            results={}
            for mode,cards in arms.items():
                names=[c['component'] for c in cards]
                results[mode]={'eligible':len(names),'covered':bool(names),'curve':{
                    str(k):{**recall(names,expected,k),'bytes':len(json.dumps(cards[:k],separators=(',',':'),allow_nan=False).encode())}
                    for k in (*KS,len(names)) if k>0},'full':recall(names,expected,len(names))}
                # Preserve requested budgets even for empty candidate lists.
                for k in KS:
                    results[mode]['curve'][str(k)]={**recall(names,expected,k),'bytes':len(json.dumps(cards[:k],separators=(',',':'),allow_nan=False).encode())}
            rows.append({'row_id':i,'gold_components':len(expected),'arms':results})
        result={'day':day,'revision':REV,'files':files,'counts':counts,'series':len(series),'metric_values':sum(map(len,series.values())),'rows':rows,'seconds':time.monotonic()-begin}
    write_new(out,(json.dumps(result,indent=2,allow_nan=False)+'\n').encode())
    print(day,'queries',len(rows),'values',result['metric_values'],'seconds',round(result['seconds'],2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--day',choices=DAYS,required=True);p.add_argument('--out',type=pathlib.Path,required=True)
    a=p.parse_args();run(a.day,a.out)
