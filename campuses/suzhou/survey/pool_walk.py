"""Conservative lower bound between surveyed garden elements and a swept strip.

The region tested is wider than the nominal path in hill_pass. Individual
crown and shrub triangles are included, not just their trunks. Does not
turn the staircase or graded garden into an accessible route.
"""
from argparse import ArgumentParser
from math import cos,sin
from pathlib import Path
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from pool_tree import verify,AXIS
from hill_plan import trail,step
from revision import require,write,digest
from check import apply,tri

PAD=1.20
WIDTH=.33
BOTTOM=.15
TOP=2.22
AXES=np.array([[cos(AXIS),-sin(AXIS),0],[sin(AXIS),cos(AXIS),0],[0,0,1]])


def local(row,index):
    v,f,_,t=row
    return (apply(v,t[index])@AXES)[tri(f)]


def line():
    return np.asarray([[trail(d),-d,step(d)] for d in np.linspace(4.27,129.72,1537)])


def audit(points,tris):
    # A triangle can count even when only one corner is in the height
    # band. Distance to the full projected triangle cannot be greater than
    # to its clipped part. Hence the result is a lower bound.
    lo,hi=tris.min(axis=1),tris.max(axis=1)
    hull=sh.convex_hull(sh.multipoints(tris[:,:,:2]))
    delta=np.array([WIDTH+PAD,PAD,BOTTOM])
    top=np.array([WIDTH+PAD,PAD,TOP])
    mins=np.minimum(points[1:],points[:-1])-delta
    maxs=np.maximum(points[1:],points[:-1])+top
    best=PAD
    where=None
    count=0
    # Sort by y once. Triangles whose bounds do not meet a strip with
    # 1.20 m clear each side cannot reduce the reported bound.
    order=np.argsort(lo[:,1])
    scores=lo[order,1]
    valid=(mins[:,1]<=hi[:,1].max())&(maxs[:,1]>=lo[:,1].min())
    for j in np.flatnonzero(valid):
        a,b=mins[j],maxs[j]
        ids=order[:np.searchsorted(scores,b[1],side='right')]
        ids=ids[((hi[ids]>=a)&(lo[ids]<=b)).all(axis=1)]
        if not len(ids):continue
        count+=len(ids)
        cross=sh.MultiPoint([p[:2]+[dx,0.] for p in points[j:j+2]
                             for dx in (-WIDTH,WIDTH)]).convex_hull
        r=sh.distance(hull[ids],cross)
        require(np.isfinite(r).all(),'triangle projection')
        k=r.argmin()
        if r[k]<best:
            best=float(r[k])
            where=dict(segment=int(j),triangle=int(ids[k]),start=points[j].tolist(),
                       end=points[j+1].tolist())
    return dict(triangles=len(tris),tested=count,bound=round(best,7),nearest=where)


def challenge(points):
    # Put a sliver inside the tested width, between two stations and
    # away from the centre and +/-0.18, +/-0.33 sample lines.
    a,b=points[1152:1154]
    x,y,z=(a+b)*.5
    item=np.array([[[x+.079,y,z+1.826],[x+.083,y+.001,z+1.729],
                    [x+.094,y-.001,z+1.986]]])
    low=audit(points,item)
    require(low['nearest']['segment']==1152 and low['bound']==0.,'missed narrow leaf')
    high=audit(points,item+[0.,0.,5.])
    require(high['bound']==PAD,'vertical rejection')
    return [low,high]


def run(site,folder,out):
    data,get=verify(site,folder)
    points=line()
    table={}
    items=data['meta']['hill']['trees']
    for p in items:
        key,index=p['key'],p['index']
        name=f'{key}/{index}'
        require(name not in table,'duplicate placement')
        table[name]=audit(points,local(get(key),index))
    for name in ('ridge_curbs','ridge_planters'):
        table[name]=audit(points,local(get(name),0))
    require(len(items)==29 and sum(v['key'].startswith('leaf_') for v in items)==4,'inventory')
    minimum=min(table,key=lambda k:table[k]['bound'])
    require(table[minimum]['bound']>.385,'contact '+minimum)
    cases=challenge(points)
    write(out,dict(packet=digest(folder/'campus.json'),segments=len(points)-1,
                   lateral=WIDTH,below=BOTTOM,above=TOP,search=PAD,items=table,
                   closest=minimum,negative=cases,script=digest(Path(__file__))))
    print('bound',minimum,table[minimum],sum(p['triangles'] for p in table.values()),
          sum(p['tested'] for p in table.values()),digest(out),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for k in ('site','folder','out'):cli.add_argument(k,type=Path)
    run(**vars(cli.parse_args()))
