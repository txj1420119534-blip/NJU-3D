"""Direct June daylight through the geometry of the conference hall.

Orthographically project the assembled faces along the solar direction
onto the carpet. Independent of lighting, colour response or render noise.
Treat clear panes as open. This is a shadow study, not an illuminance test.
"""
import argparse
from pathlib import Path
from math import radians,cos,sin
import json
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'campus'))
from geometry import read_model,GRID,mapxy,rotate,FIT
from tech_frame import CENTER
from conference_rooms import CARPET,HALL,WEST,IMAGE
from check import apply,tri


def offset(hour):
    a,d,h=map(radians,(31.355,23.44,15*(hour-12)))
    x,y=rotate(-cos(d)*sin(h),cos(a)*sin(d)-sin(a)*cos(d)*cos(h),
               radians(FIT['meridian_convergence'])-GRID)
    z=sin(a)*sin(d)+cos(a)*cos(d)*cos(h)
    return np.array([-x/z,-y/z])


def strips(mask,lo,step):
    change=np.diff(np.r_[0,mask,0].astype('i4'))
    return np.round(np.array([np.flatnonzero(change==1),
                    np.flatnonzero(change==-1)]).T*step+lo,3).tolist()


def sample(model,hour):
    meta,read=read_model(model)
    x0=WEST+.872
    step=.01
    samples=1+int((IMAGE-1.092-x0)/step)
    origin=np.array(mapxy(*CENTER))
    direction=offset(hour)
    rows=HALL+np.array([-7.31,-4.657,-2.198,-.273,.817,3.726,5.53,7.99])
    blocked=np.zeros((len(rows),samples),bool)
    detail={}
    for p in meta['parts']:
        if p['key']!='forum' and not p['key'].startswith('forum_'):continue
        v,f,ma,poses=read(p)
        keep=np.array([a[3]!='clear' for a in meta['materials']])[ma]
        vertices=apply(v,poses[0])
        vertices[:,:2]=(vertices[:,:2]-origin)@np.array([[cos(GRID),-sin(GRID)],
                                                         [sin(GRID),cos(GRID)]])
        v=vertices[tri(f[keep])].astype(float)
        v=v[v[:,:,2].max(1)>CARPET+.038]
        q=v[:,:,:2]+(v[:,:,2:]-CARPET-.009)*direction
        if not len(q):continue
        bounds=q.min(1),q.max(1)
        cover=np.zeros_like(blocked)
        for j,y in enumerate(rows):
            a=q[(bounds[0][:,1]<y)&(bounds[1][:,1]>=y)]
            b=np.roll(a,-1,axis=1)
            hit=(a[:,:,1]<y)!=(b[:,:,1]<y)
            if not len(a):continue
            h=a[:,:,0]+(y-a[:,:,1])*(b[:,:,0]-a[:,:,0])/np.where(hit,b[:,:,1]-a[:,:,1],1.)
            if not (hit.sum(1)==2).all():raise ValueError(p['key'])
            edges=np.clip(np.ceil((h[hit].reshape(-1,2)-x0)/step),0,samples).astype('i4')
            edges.sort(axis=1)
            changes=np.bincount(edges[:,0],minlength=samples+1)-np.bincount(edges[:,1],minlength=samples+1)
            cover[j]=np.cumsum(changes[:-1])>0
        detail[p['key']]=strips(~cover[3],x0,step)
        blocked|=cover
    out=[strips(~r,x0,step) for r in blocked]
    return dict(hour=hour,offset=direction.tolist(),bands=out,detail=detail,
                samples_per_line=samples,spacing_m=step,y_m=rows.tolist())


def run(model):
    return dict(afternoon=sample(model,14.19),morning=sample(model,9.81))


def validate(report):
    from conference_roof import BAY
    rows=report['afternoon']['bands']
    clear=[r for r in rows if len(r)>=8]
    assert len(clear)>=4
    for r in clear:
        centers=np.mean(r,axis=1)
        assert abs(float(np.median(np.diff(centers)))-BAY)<.135
    assert sum(map(len,report['morning']['bands']))<sum(map(len,rows))*.23


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('model',type=Path)
    ap.add_argument('--output',type=Path)
    ap.add_argument('--strict',action='store_true')
    args=ap.parse_args()
    report=run(args.model)
    if args.output:
        with args.output.open('x') as f:json.dump(report,f,indent=2,ensure_ascii=False,allow_nan=False)
    if args.strict:validate(report)
