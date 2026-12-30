"""Join browser motion, cab transforms and full-resolution Embree hits."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
GUIDE=HERE.parent/'guide'
sys.path.append(str(GUIDE))
from refine import conflicts,load_hits,read
from figures_check import swept


def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def need(value,reason):
    if not value:raise ValueError(reason)


def motion(out,table):
    raw=[]
    movers=set()
    updates=0
    with (out/'poses.txt').open() as f:
        for row in f:
            command,*args=row.split()
            if command=='D':
                need(len(args)==6 and all(math.isfinite(float(v)) for v in args[1:]),row)
                movers.add(args[0])
                updates+=1
            else:
                need(command=='P' and len(args)==6,row)
                raw.append([float(v) for v in args])
    valid=(out/'moving.txt').read_text().splitlines()
    need(int(valid[0])==len(movers)==100 and
         movers=={a.split()[0] for a in valid[1:]},'moving pieces')
    poses=np.asarray(raw)
    need(poses.shape==(len(table),6) and np.isfinite(table).all(),'sample count')
    need(np.array_equal(poses[:,:3],table[:,:3]) and
         np.max(np.abs(poses[:,3:6]-table[:,3:6]))<.0001,'ray positions')
    return poses,dict(movers=len(movers),updates=updates,poses=len(poses),rays=62*len(poses))


def coverage(table):
    need(len(table)>0,'no samples')
    return dict(samples=len(table),side_min_m=float(table[:,6].min()),
                above_min_m=float(table[:,8].min()),below_min_m=float(table[:,9].min()),
                below_max_m=float(table[:,9].max()))


def profile(poses,track,item):
    """Keep all turns, changes of level and the ends of the short steps.
    Distance along this trace is horizontal. A lift adds no horizontal length.
    """
    pos=poses[poses[:,0]==track]
    xyz=pos[:,3:].copy()
    xyz[:,2]-=1.63
    delta=np.linalg.norm(np.diff(xyz[:,:2],axis=0),axis=1)
    s=np.r_[0.,delta.cumsum()]
    steps=sum(math.ceil(math.dist(u,v)/.135) for u,v in zip(item['dots'],item['dots'][1:]))
    need(len(delta)==steps and delta.min()>0 and delta.max()<=.135001 and
         abs(s[-1]-item['metres'])<.01,item['key'])
    events=item['events']
    jump=np.nonzero(np.abs(np.diff(xyz[:,2]))>.02601)[0]
    need(len(jump)==len(events),'vertical leg count')
    rid=poses[poses[:,0]==track+100]
    stops=[]
    for i,b,e in zip(jump,np.unique(rid[:,1]),events,strict=True):
        leg=rid[rid[:,1]==b]
        here=xyz[i]
        fin=leg[-1,5]-1.63
        need(np.linalg.norm(here[:2]-leg[:,3:5],axis=1).max()<.001 and
             abs(s[i]-e['at'])<.01 and abs(fin-e['z'])<.021,'boarding position')
        levels=np.r_[here[2],leg[:,5]-1.63]
        need((np.diff(levels)*np.sign(fin-here[2])>=-.00001).all(),'car reversal')
        stops.append(dict(index=int(i),x=round(here[0],4),y=round(here[1],4),
                          start=round(here[2],5),end=round(fin,5),at=round(s[i],4)))
    # Thin long, flat and straight stretches. Preserve both sides of rides
    # and the intermediate meter marks through sloped spaces.
    ids=np.unique(np.r_[0,len(xyz)-1,np.nonzero(np.diff(pos[:,1])!=0)[0],
                        jump,jump+1,np.arange(0,len(xyz),7)])
    trace=np.c_[s,xyz][ids].round(4).tolist()
    return dict(trace=trace,stops=stops)


def inspect(model,out):
    doc=read(out/'check.json')
    items=read(out/'routes.json')
    table=load_hits(out/'verify.csv')
    poses,stats=motion(out,table)
    need(doc['failed']==0 and len(doc['results'])==16 and len(items)==8,'coverage')
    need(doc['model']==digest(model/'mesh.bin'),'wrong mesh')
    bad=conflicts(table)
    if bad.any():
        raise ValueError((int(bad.sum()),'failed rays',table[bad][:4]))
    need(np.min(table[:,6])>=.385,'step-free lateral clearance')
    heads=np.r_[True,np.diff(poses[:,0]%100)!=0]
    swept_stats=swept(model,poses[:,3:6],heads)
    need(heads.sum()==16 and min(q['m'] for q in swept_stats['nearest'])>=.385,
         ('static people',swept_stats['nearest'][:3]))
    stats['figures']=swept_stats
    expected=set()
    paths={}
    totals={}
    for rate in (1,8):
        carriers=set()
        group=[q for q in doc['results'] if q['rate']==rate]
        need(len(group)==len(items),'speed coverage')
        for i,(spec,run) in enumerate(zip(items,group,strict=True),1):
            k=spec['key']
            need(k==run['name'] and run['rides']==len(spec['events']) and
                 abs(spec['metres']-run['walk'])<.01 and run['ride_floor']<.001
                 and run['peak']<.02601 and run['drift']<.004,k)
            carriers.update(run['carriers'])
            track=i+(1000 if rate==8 else 0)
            for mode,count in [(0,run['contacts']+1),(100,run['aboard']),(200,run['waiting'])]:
                expected.add(track+mode)
                rows=table[table[:,0]==track+mode]
                need(count==len(rows) and (np.diff(rows[:,2])>0).all(),(k,rate,mode,count,len(rows)))
                if not mode:need(np.array_equal(rows[:,2],np.arange(count)),(k,'missing step'))
            route=profile(poses,track,spec)
            if rate==1:paths[k]=route
            else:need(paths[k]==route,(k,'speed changed path'))
        need(len(carriers)==8,'car count')
        totals[str(rate)]={key:sum(q[key] for q in group) for key in
                           ('walk','contacts','rides','calls','aboard','waiting')}
    need(set(table[:,0])==expected,'unknown input')
    for mode,key in enumerate(('ground','passenger','call')):
        stats[key]=coverage(table[(table[:,0]%1000)//100==mode])
    code={p.name:digest(p) for p in [HERE/k for k in (
        'levelwalk.js','level.test.js','lifts.js','walk.js','test_stream.js','levelcheck.py',
        'levelreport.py','circuits.py','accessible.py')]+[GUIDE/'inside.cpp',GUIDE/'refine.py',
        GUIDE/'figures_check.py',
        HERE.parent/'film/preview.cpp']}
    files={k:digest(out/k) for k in ('poses.txt','static.txt','moving.txt','verify.csv','check.json')}
    result=dict(model=doc['model'],scene=digest(model/'campus.json'),itineraries=digest(out/'routes.json'),
                totals=totals,stats=stats,files=files,code=code,results=doc['results'])
    return result,paths


def write(target,doc,pretty):
    with target.open('x') as f:
        json.dump(doc,f,ensure_ascii=False,indent=2 if pretty else None,
                  separators=None if pretty else (',',':'),allow_nan=False)
        f.write('\n')


if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('model',type=Path)
    a.add_argument('out',type=Path)
    a.add_argument('target',type=Path)
    a.add_argument('--summary',type=Path)
    args=a.parse_args()
    doc,paths=inspect(args.model,args.out)
    write(args.target,{**doc,'paths':paths},False)
    if args.summary:write(args.summary,{**doc,'proof':digest(args.target)},True)
    print(doc['totals'],{k:v for k,v in doc['stats'].items() if k!='figures'})
    print('people',doc['stats']['figures']['nearest'][0])
