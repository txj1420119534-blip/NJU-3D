"""Install the southeast context without modifying the surveyed campus."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from gardencheck import Audit
from assemble import digest,index,record,compare
from geometry import Scene,read_model
from outlook import CITY,ISLAND,RIDGE,CONTEXT,homes,hills,yard


def build(parent,out,town=False):
    prior=Audit(parent)
    log=json.loads((parent/'splice.json').read_text())
    if (log['preview'] or log['mesh']!=digest(parent/'mesh.bin')
            or log['catalogue']!=digest(parent/'campus.json')
            or not prior.meta['meta'].get('readers',{}).get('aisles')
            or 'horizon' in prior.meta['meta']
            or any(CITY in log[k] for k in ('changed','plants','added'))):
        raise ValueError('requires the complete seating revision')
    out.mkdir()
    trial=Scene(prior.meta['seed'])
    edits=dict(district=homes(trial,prior,town),land=hills(trial),layers=[CITY,ISLAND,RIDGE])
    if town:
        from towers import install,ZONE,ESTATE
        edits['town']=install(trial,yard(prior,ZONE))
        edits['layers'].append(ESTATE)
    trial.save(out/'pieces')
    model,read=read_model(out/'pieces')
    extra=index(model)
    if (model['frame']!=prior.meta['frame'] or model['materials']!=prior.meta['materials']
            or list(extra)!=edits['layers'] or any(
                p['group']!=CONTEXT or p['lod']!=3 or p['instances']!=1 for p in extra.values())
            or (set(extra)&prior.parts.keys())!={CITY}):
        raise ValueError('review registration')
    compare(prior.parts[CITY],prior.raw,extra[CITY],read)
    dest=out/'site'
    dest.mkdir()
    totals=Counter()
    preserved=sha256()
    untouched=0
    parts=[]
    with (dest/'mesh.bin').open('xb') as f:
        for k in [*prior.parts,*edits['layers'][1:]]:
            if k in extra:
                p=extra[k].copy()
                buf=record(read,p)
                post=sha256(buf).hexdigest()
                if k==CITY:
                    before=sha256(record(prior.raw,prior.parts[k])).hexdigest()
                    if before==post:raise ValueError(k)
                    log['changed'][k]=[before,post]
                else:
                    log['added'][k]=post
            else:
                p=prior.parts[k].copy()
                buf=record(prior.raw,p)
                if not any(k in log[g] for g in ('changed','added','plants')):
                    preserved.update(buf)
                    untouched+=1
            p['offset']=f.tell()
            f.write(buf)
            parts.append(p)
            n=p['instances']
            totals.update(parts=1,polygons=n*p['faces'],instances=n,
                          triangles=n*p['triangles'],unique_triangles=p['triangles'])
    added=len(extra)-1
    if (untouched!=log['preserved']-1 or len(parts)!=len(prior.parts)+added or
            totals['instances']!=prior.meta['summary']['instances']+added):
        raise ValueError('inventory')
    city=prior.meta['meta']['city'].copy()
    delta=len(edits['district']['roofs'])-len(edits['district']['prior_floor_counts'])
    if town:delta+=len(edits['town']['placements'])-edits['town']['prior_towers']
    city['inferred_residential']+=delta
    city['reference']+=' + eastbank.json'
    if town:city['reference']+=' + shadows.py'
    meta=dict(prior.meta['meta'],city=city,horizon=edits)
    data=dict(prior.meta,parts=parts,summary=dict(totals),meta=meta)
    with (dest/'campus.json').open('x') as f:
        f.write(json.dumps(data,ensure_ascii=False,indent=1,allow_nan=False)+'\n')
    check=Audit(dest)
    for k,p in check.parts.items():
        expected=record(read,extra[k]) if k in extra else record(prior.raw,prior.parts[k])
        if record(check.raw,p)!=expected:raise ValueError(k)
    log.update(parent={k:log[k] for k in ('catalogue','mesh')},
               mesh=digest(dest/'mesh.bin'),catalogue=digest(dest/'campus.json'),
               summary=dict(totals),preserved=untouched,preserved_sha256=preserved.hexdigest())
    with (dest/'splice.json').open('x') as f:
        f.write(json.dumps(log,indent=1)+'\n')
    print(log['summary'],log['mesh'],log['catalogue'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('parent',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--town',action='store_true',help='rebuild both sides of the far canal')
    build(**vars(parser.parse_args()))
