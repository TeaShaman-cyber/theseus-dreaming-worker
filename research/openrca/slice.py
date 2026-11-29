"""Metrics-only retrospective discovery; no model or ground truth in ranking."""
import csv, collections, datetime, hashlib, json, math, pathlib, re, statistics, time
ROOT=pathlib.Path(__file__).parent
TZ=datetime.timezone(datetime.timedelta(hours=8))
DAY='2020-04-11'
def card(points,start,end,causal):
    baseline=[v for t,v in points if t<start or (not causal and t>=end)]
    window=[(t,v) for t,v in points if start<=t<end]
    if len(baseline)<20 or len(window)<3:return None
    m=statistics.median(baseline)
    mad=statistics.median(abs(v-m) for v in baseline)
    scale=max(1.4826*mad,.01*abs(m),1e-9)
    peak=max(window,key=lambda tv:(abs(tv[1]-m),-tv[0]))
    return dict(score=abs(peak[1]-m)/scale,baseline_n=len(baseline),window_n=len(window),median=m,mad=mad,peak_time=peak[0],peak_value=peak[1])
def rank(rows):
    groups=collections.defaultdict(list)
    for row in rows:groups[row['component']].append(row)
    for v in groups.values():v.sort(key=lambda r:(-r['score'],r['file'],r['metric']))
    return [dict(component=k,metrics=v[:2]) for k,v in sorted(groups.items(),key=lambda kv:(-kv[1][0]['score'],kv[0]))[:10]]
def epoch(clock):
    return int(datetime.datetime.fromisoformat(DAY+'T'+clock+':00').replace(tzinfo=TZ).timestamp()*1000)
def main():
    begin=time.monotonic()
    manifest=json.loads((ROOT/'manifest.json').read_text())
    for x in manifest['files']:
        p=ROOT/pathlib.Path(x['path']).name
        assert p.stat().st_size==x['size']
        with p.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==x['sha256']
    series=collections.defaultdict(list);counts={}
    for f in sorted(ROOT.glob('metric*.csv')):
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
    windows=[]
    with (ROOT/'query.csv').open() as f:
        for i,r in enumerate(csv.DictReader(f)):
            if 'April 11, 2020' not in r['instruction']:continue
            clocks=re.findall(r'\b\d\d:\d\d\b',r['instruction'])
            assert len(clocks)==2
            windows.append((i,epoch(clocks[0]),epoch(clocks[1])))
    assert len(windows)==6
    predictions=[]
    for i,start,end in windows:
        raw_rows=sum(sum(start<=t<end for t,v in pts) for pts in series.values())
        arms={}
        for mode in ('retrospective','causal'):
            cards=[]
            for (file,component,metric),pts in series.items():
                c=card(pts,start,end,mode=='causal')
                if c is not None:cards.append(dict(file=file,component=component,metric=metric,**c))
            candidates=rank(cards)
            encoded=json.dumps(candidates,separators=(',',':'),allow_nan=False).encode()
            arms[mode]=dict(eligible_series=len(cards),candidates=candidates,card_bytes=len(encoded))
        predictions.append(dict(query_row=i,start=start,end=end,window_metric_values=raw_rows,arms=arms))
    # Evaluation phase only, labels never enter rank().
    with (ROOT/'record.csv').open() as f: gold=list(csv.DictReader(f))
    totals={}
    for mode in ('retrospective','causal'):
        tally=collections.Counter()
        for p in predictions:
            matches=[r for r in gold if p['start']<=int(r['timestamp'])*1000<p['end']]
            assert len(matches)==1
            expected=matches[0]['component'];a=p['arms'][mode]
            names=[x['component'] for x in a['candidates']]
            a['rank_of_recorded_component']=names.index(expected)+1 if expected in names else None
            tally.update(n=1,covered=bool(names),top1=expected in names[:1],top3=expected in names[:3],top10=expected in names,card_bytes=a['card_bytes'])
        totals[mode]=dict(tally)
    output=dict(manifest=manifest,counts=counts,series=len(series),metric_values=sum(len(x) for x in series.values()),components=len({c for _,c,_ in series}),totals=totals,windows=[dict(query_row=p['query_row'],window_metric_values=p['window_metric_values'],arms={k:{x:y for x,y in v.items() if x!='candidates'} for k,v in p['arms'].items()}) for p in predictions],elapsed_seconds=time.monotonic()-begin)
    (ROOT/'summary.json').write_text(json.dumps(output,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in output.items() if k!='manifest'},indent=2))
if __name__=='__main__':main()

