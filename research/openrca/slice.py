"""Metrics-only retrospective discovery; no model or ground truth in ranking."""
import collections, datetime, statistics
TZ=datetime.timezone(datetime.timedelta(hours=8))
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

