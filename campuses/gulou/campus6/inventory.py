"""Persistent way keys, explicit provenance and campus projection checks, without bpy."""
import csv
import json
import math
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def entries(raw):
    with (HERE/'catalogue.csv').open(encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    data = {int(e['osm_way']):e for e in rows}
    records = {o['id']:o for o in raw['buildings'] if not o['asset']}
    if len(rows)!=120 or set(data)!=set(records) or len(raw['buildings'])!=131:
        raise ValueError('Inspect changed building footprint identifiers')
    if raw['report']['epsg']!=32650 or math.dist(raw['report']['origin'],[667633.329,3548361.669])>.002:
        raise ValueError('Different map grid')
    for key,meta in data.items():
        b = records[key]
        n = int(meta['levels'])
        # JJC4 40b, 57b-58a show five floors in the central block.
        explicit=(key==88778622 and str(b['levels'])=='4' and n==5 and meta['level_evidence']=='JJC4')
        if not 1<=n<=32 or (b['levels'] and n!=int(b['levels']) and not explicit):
            raise ValueError((key,n,b['levels']))
        if b['label'] and b['label']!=meta['name']:
            raise ValueError((key,b['label']))
        a = b['ring']
        if sum(p[0]*q[1]-q[0]*p[1] for p,q in zip(a,a[1:]+a[:1]))<=0:
            raise ValueError('Non-positive ring '+str(key))
        yield {**b,**meta,'levels':n,'osm_levels':b['levels']}


def summary(raw):
    records = list(entries(raw))
    return {k:dict(Counter(o[k] for o in records)) for k in ('tier','level_evidence','family')}


if __name__=='__main__':
    import sys
    print(json.dumps(summary(json.loads(Path(sys.argv[1]).read_text())),indent=2))
