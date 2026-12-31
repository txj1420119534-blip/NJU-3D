"""Check the two south cheek options against actual N8 triangles.

Use the conservative closed box of every added slab or chamfered panel.
All placements are expressed back in the east-wing coordinate system.
"""
import argparse
from collections import Counter
import hashlib
import math
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cheek import build,payload,DAY,dim,identity,digest,write,require,read_model,MODEL,SCENE
from geometry import AXIS,NAMES


def boxes(trim):
    m,design=build(trim)
    desc,(v,f,ma,poses)=payload(m,0)
    require(abs(poses[0,3]-AXIS)<1e-6,'different frame')
    edges=np.stack((f,np.roll(f,-1,axis=1)),axis=-1).reshape(-1,2)
    a,b=np.unique(edges,axis=0,return_counts=True)
    require((b==1).all() and set(map(tuple,a))==set(map(tuple,a[:,::-1])),'unmatched edges')
    require((np.unique(f)==np.arange(len(v))).all(),'unused point')
    ids=np.r_[np.arange(680)*12,8160+np.arange(11)*8]
    if trim:
        ids=np.r_[ids,8248+np.arange(60)*12,8968+np.arange(4)*8]
    lo=np.minimum.reduceat(v,ids,axis=0).astype(float)
    hi=np.maximum.reduceat(v,ids,axis=0).astype(float)
    require(((hi-lo).min()>1e-4) and len(ids)==(755 if trim else 691),'slab count')
    # The bounding boxes of the trial's solids must not overlap each other.
    for i in range(len(ids)):
        require(not (((hi[i]>lo[i+1:])&(hi[i+1:]>lo[i])).all(1)).any(),('overlap',i))
    # Loop winding is outward for every face of every separate convex solid.
    inside=np.repeat(.5*(lo+hi),np.diff(np.r_[ids,len(v)]),axis=0)
    require((inside[f]==inside[f[:,0:1]]).all(),'panel ownership')
    corners=v[f].astype(float)
    for sl in ((0,1,2),(0,2,3)):
        p,q,r=(corners[:,j] for j in sl)
        normals=np.cross(q-p,r-p)
        require(((normals*(p-inside[f[:,0]])).sum(1)>1e-12).all(),'face winding')
    return lo,hi,dict(boxes=len(ids),vertices=len(v),quads=len(f),
                      sha256=hashlib.sha256(b''.join(k.tobytes() for k in (v,f,ma,poses))).hexdigest())


def hits_box(tri,centre,half):
    """Apply the 13 separating axes of a box vs. a triangle including touch."""
    edges=np.roll(tri,-1,axis=0)-tri
    axes=np.concatenate((np.eye(3),np.cross(edges[0],edges[1])[None,:],
                         np.cross(edges[:,None,:],np.eye(3)).reshape(-1,3)))
    projected=tri@axes.T
    c=centre@axes.T
    radius=half@abs(axes.T)+1e-12
    return ((c-radius<=projected.max(0))&(c+radius>=projected.min(0))).all(1)


def sat_checks():
    c=np.zeros((1,3))
    h=np.ones_like(c)
    for tri,hit in [
            ([(2,0,0),(0,2,0),(0,0,2)],True),
            ([(4,0,0),(0,4,0),(0,0,4)],False),
            ([(1,1,1),(2,1,1),(1,2,1)],True),
            ([(2,0,0),(2,0,0),(2,0,0)],False),
            ([(-1,-3,.99),(0,0,1.2),(1,-3,.99)],False),
            ([(-1,-3,.99),(0,0,.9),(1,-3,.99)],True)]:
        a=np.asarray(tri,float)
        for k in range(3):
            require(hits_box(np.roll(a,k,axis=1),c,h).item()==hit,'box test')
    return 18


def neighbours(info,streams,lo,hi,margin):
    """Conservative world bounds, exact transformed bounds, then triangles."""
    low=lo.min(0)-margin
    high=hi.max(0)+margin
    inv=np.array([[math.cos(AXIS),-math.sin(AXIS),0.],
                  [math.sin(AXIS),math.cos(AXIS),0.],[0.,0.,1.]])
    for p in info['parts']:
        v,f,ma,poses=streams(p)
        bounds=np.asarray(p['bounds'])
        scale=np.asarray(poses[:,4],float)
        require((scale>0).all(),'negative scale')
        centre=poses[:,:3].astype(float)@inv
        # Absolute origin offsets are large for several whole-campus parts.
        r=np.linalg.norm(np.maximum(abs(bounds[0]),abs(bounds[1])))*scale[:,None]
        broad=((centre+r>low)&(centre-r<high)).all(1)
        for j in np.nonzero(broad)[0]:
            angle=float(poses[j,3])-AXIS
            co,si=math.cos(angle),math.sin(angle)
            rot=np.array([[co,si,0.],[-si,co,0.],[0.,0.,1.]])*scale[j]
            b0=bounds[0,:,None]*rot
            b1=bounds[1,:,None]*rot
            if np.any(centre[j]+np.maximum(b0,b1).sum(0)<low) or \
                    np.any(centre[j]+np.minimum(b0,b1).sum(0)>high):
                continue
            coords=v.astype(float)@rot+centre[j]
            for start in range(0,len(f),65536):
                target=f[start:start+65536]
                pts=coords[target]
                close=((pts.max(1)>=low)&(pts.min(1)<=high)).all(1)
                for idx in np.nonzero(close)[0]:
                    for side in [(0,1,2),(0,2,3)]:
                        if side[1]==2 and target[idx,2]==target[idx,3]:
                            continue
                        abc=pts[idx,list(side)]
                        yield (p['key'],int(j),int(start+idx),side[1]),abc


def clear(site):
    identity(site)
    a,streams=read_model(site)
    require(len(a['parts'])==1132 and [x[0] for x in a['materials']]==NAMES,'edition')
    info=dict(scene=SCENE,mesh=MODEL,tests=sat_checks())
    info['circuits']={}
    for p in a['parts']:
        if p['key'] in DAY:
            ma=streams(p)[2]
            x=dim(p,ma)
            info['circuits'][p['key']]=int((x!=ma).sum())
    require(info['circuits']==DAY,'changed circuits')
    info['upper']=boxes(False)[-1]
    lo,hi,info['trim']=boxes(True)
    margins=(.0,.001,.003,.005,.01,.02,.05)
    count={m:0 for m in margins}
    samples={}
    keys=Counter()
    centre=(lo+hi)*.5
    half=(hi-lo)*.5
    for source,tri in neighbours(a,streams,lo,hi,max(margins)):
        keys[source[0]]+=1
        ids=np.where(((hi+max(margins)>=tri.min(0))&(lo-max(margins)<=tri.max(0))).all(1))[0]
        if len(ids):
            for m in margins[::-1]:
                hit=ids[hits_box(tri,centre[ids],half[ids]+m)]
                if not len(hit):
                    break
                count[m]+=len(hit)
                if m not in samples:
                    samples[m]=dict(face=source,solid=int(hit[0]))
    info.update(near_triangles=dict(keys),inflated_pairs={str(m):int(v) for m,v in count.items()},
                first_witness={str(m):v for m,v in samples.items()})
    require(bool(keys) and count[0]==0 and count[.001]==0,('too close',count,samples))
    identity(site)
    return info


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('site',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    results=clear(args.site)
    results['code']={name:digest(HERE/name) for name in ('cheek.py','cheek_check.py')}
    write(args.out,results)
    print(results['near_triangles'],results['inflated_pairs'],digest(args.out))
