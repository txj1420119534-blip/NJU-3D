"""Measure and render local changes to six otherwise walkable approaches.

Use the same full N8 assembly throughout. Only the traveller moves. Each
comparison retains a bearing and lens. The chosen views are recorded strides,
not interpolated eye poses or placements projected onto a guessed elevation.
"""
from argparse import ArgumentParser
from pathlib import Path
import math
import sys
from types import SimpleNamespace

import numpy as np
import shapely as sh
from shapely.ops import nearest_points

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from level import (assemble,code,contacts,digest,load,original,replay,require,write)
from figures_check import swept
from geometry import read_model
from check import apply
sys.path.insert(0,str(HERE.parent/'film'))
from frame import run

KEYS={(26,41):'Person',(35,55):'Bridge',(39,52):'Rail',
      (54,55):'Turn',(25,26):'Rocks',(7,37):'Door'}


def both(source,links,site):
    old=load(HERE/'approaches.json')
    new=load(source)
    subset=[]
    for k in KEYS:
        e=next(r for r in new['edges'] if (r['a'],r['b'])==k)
        subset.append(e)
    require([(v['a'],v['b']) for v in old['edges']]==list(KEYS),'wrong cases')
    ref=original(site,links)
    return assemble(ref,old['origin'],old['edges']),assemble(ref,new['origin'],subset)


def slice_hull(triangle,lo,hi):
    # Convex hull of all plane crossings, independent of polygon clipping.
    points=[p[:2] for p in triangle if lo<=p[2]<=hi]
    for a,b in zip(triangle,np.roll(triangle,-1,axis=0)):
        if a[2]==b[2]:continue
        for h in (lo,hi):
            t=(h-a[2])/(b[2]-a[2])
            if 0<=t<=1:points.append(a[:2]+t*(b[:2]-a[:2]))
    return sh.MultiPoint(points).convex_hull if points else None


def witness(pts,raw,parts,get):
    i=int(np.argmin(raw[:,2]))
    gap=float(raw[i,2])
    k,j,f=map(int,raw[i,3:])
    if gap==.5:
        require(k==j==f==-1,'range limit')
        return dict(step=None,gap=gap)
    v,fc,m,t=get(parts[k])
    p=apply(v[fc[f].astype(int)].astype(float),t[j])
    a,b=pts[i:i+2]
    lo=min(a[2],b[2])-1.63+.034
    hi=max(a[2],b[2])+.084
    track=sh.LineString([a[:2],b[:2]])
    near=[]
    for tri in (p[:3],p[[0,2,3]]):
        hull=slice_hull(tri,lo,hi)
        if hull is not None:
            x,y=nearest_points(track,hull)
            near.append((float(x.distance(y)),[x.x,x.y],[y.x,y.y],list(sh.get_coordinates(hull).tolist())))
    d,on_path,on_obstacle,outline=min(near,key=lambda r:r[0])
    require(abs(d-gap)<.000002,'geometry disagreement')
    return dict(step=i+1,gap=gap,object=parts[k]['key'],instance=j,face=f,independent=d,
                path=on_path,obstacle=on_obstacle,projection=outline)


def results(folder,graph,site,layout,parts,get,positive):
    require(load(folder/'paths.json')==graph,'path changes')
    scan=load(folder/'scan.json')
    require(scan['code']==code() and scan['layout']==digest(layout),'scan inputs')
    r=load(folder/'report.json')
    require(r['graph']==digest(folder/'paths.json') and r['mode']=='links' and
            r['model']==graph['model'] and r['scene']==graph['scene'] and
            scan['points']==r['samples']==digest(folder/'points.txt') and
            scan['distances']==digest(folder/'distance.txt') and
            scan['report']==digest(folder/'report.json'),'track identity')
    tab=np.loadtxt(folder/'distance.txt')
    pose={}
    cursor=0
    reverse={(b,a) for a,b in KEYS}
    require([(e['a'],e['b']) for e in r['rows']]==sorted(set(KEYS)|reverse),'directions')
    with (folder/'points.txt').open('rb') as f:
        for ver in r['rows']:
            require(ver['error'] is None,'disconnected')
            n=ver['count']
            data=b''.join(next(f) for _ in range(n+1))
            section=tab[cursor:cursor+n]
            row,trace=contacts(graph,ver,data,section,parts)
            eye=trace[:,2:]
            info=witness(eye,section,parts,get)
            require(positive==(info['gap']>=.3851),'expected correction')
            k=row['a'],row['b']
            pose[k]=(eye,info)
            cursor+=n
        require(cursor==len(tab) and not f.read(),'unexpected contacts')
    original=np.vstack([v[0] for v in pose.values()])
    start=np.zeros(len(original),dtype=bool)
    start[np.cumsum([0]+[len(v[0]) for v in list(pose.values())[:-1]])]=True
    people=swept(site,original,start)
    minimum=min((p['m'] for p in people['nearest']),default=1.)
    require(people['segments']==cursor and (not positive or minimum>=.385),'people')
    return pose,dict(graph=r['graph'],trace=r['samples'],distances=scan['distances'],
                     steps=cursor,min_figure_m=minimum)


def select(earlier,later):
    old,obstacle=earlier
    new,nearest=later
    k=obstacle['step']
    d=np.linalg.norm(old[:,:2]-obstacle['path'],axis=1)
    prior=np.where((d>=2.22)&(np.arange(len(d))<k))[0]
    require(len(prior)>0,'no approach')
    before=int(prior[-1])
    axis=old[k,:2]-old[before,:2]
    axis=axis/np.linalg.norm(axis)
    offset=new[:,:2]-old[before,:2]
    length=np.linalg.norm(offset,axis=1)
    side=offset@axis
    good=np.where(length<1.1)[0]
    require(len(good)>0,'no comparable stride')
    after=int(good[np.argmin(abs(side[good])+.012*length[good])])
    require(abs(side[after])<.115,'station match')
    sight=np.array([axis[0],axis[1],-.403])
    def frame(path,idx):
        p=path[idx]
        return dict(step=idx,eye=p.tolist(),target=(p+4*sight).tolist(),lens=21.5)
    shots=[frame(old,before),frame(new,after)]
    require(abs(shots[0]['eye'][2]-shots[1]['eye'][2])<.025,'unequal height')
    return shots,dict(shift_m=float(length[after]),along_m=float(side[after]),
                      before=obstacle,after=nearest)


def analyse(site,links,before,after,source):
    scene,get=read_model(site)
    a,b=both(source,links,site)
    args=(site,links/'layout.txt',scene['parts'],get)
    old,prior=results(before,a,*args,False)
    new,recent=results(after,b,*args,True)
    cameras={}
    pairs=[]
    for (x,y),label in KEYS.items():
        shots,details=select(old[x,y],new[x,y])
        for key,item in zip(('Old','New'),shots):
            cameras[label+key]=item
        reverse=[v[y,x][1]['gap'] for v in (old,new)]
        pairs.append(dict(a=x,b=y,key=label,**details,reverse=reverse))
    return dict(model=b['model'],scene=b['scene'],prior=prior,recent=recent,
                pairs=pairs,cameras=cameras)


def render(site,tool,doc,out):
    data=load(site/'campus.json')
    require(doc['scene']==digest(site/'campus.json') and doc['model']==digest(site/'mesh.bin'),
            'changed materials or geometry')
    aux=out/'scene'
    aux.mkdir(parents=True)
    (aux/'mesh.bin').symlink_to((site/'mesh.bin').resolve())
    write(aux/'campus.json',dict(parts=data['parts'],materials=data['materials'],cameras=doc['cameras']))
    run(SimpleNamespace(model=aux,out=out/'views',tool=tool,cameras=list(doc['cameras']),
                        width=864,height=486,samples=9,motion=False,threads=1,
                        movie=False,preview_jpeg=True,sun=1.,ambient=1.,exposure=1.))
    write(out/'record.json',dict(scene=doc['scene'],model=doc['model'],renderer=digest(tool),
                                 shots=digest(out/'views/run.json'),cameras=doc['cameras']))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=['replay','compare','render'])
    for key in ('site','links','source','before','after','report'):
        cli.add_argument(key,type=Path)
    cli.add_argument('--tool',type=Path)
    cli.add_argument('--out',type=Path)
    args=cli.parse_args()
    if args.action=='replay':
        a,b=both(args.source,args.links,args.site)
        replay(args.site,args.links,args.tool,a,args.before)
        replay(args.site,args.links,args.tool,b,args.after)
    report=analyse(args.site,args.links,args.before,args.after,args.source)
    if args.action=='render':
        require(load(args.report)==report,'changed paths')
        render(args.site,args.tool,report,args.out)
    else:
        write(args.report,report)
    for pair in report['pairs']:
        print(pair['key'],pair['before']['gap'],pair['after']['gap'],pair['shift_m'])
