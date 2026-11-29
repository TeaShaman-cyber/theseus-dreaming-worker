"""Whole-card prefix budgets, with rigorous bounds from archived coarse curves."""
import json
BUDGETS=(1024,2048,4096,8192,16384)

def encoded_size(cards):
    return len(json.dumps(cards,separators=(',',':'),allow_nan=False).encode('utf-8'))

def prefix(cards,budget):
    if budget<2:raise ValueError('budget cannot fit empty JSON array')
    size=2
    count=0
    for card in cards:
        extra=encoded_size(card)+(1 if count else 0)
        if size+extra>budget:break
        size+=extra
        count+=1
    return cards[:count]

def bounds(arm,budget):
    lower=0
    upper=arm['full']['hit']
    for point in arm['curve'].values():
        if point['bytes']<=budget:lower=max(lower,point['hit'])
        else:upper=min(upper,point['hit'])
    assert lower<=upper
    return lower,upper
