"""Test the hypothetical sports fit-out, using the saved physical mesh.

This checks internal consistency, not the capacity of the real hall.
Sight rays go from the game to each seat for efficient grouping.
"""
from collections import Counter
from math import cos,sin
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'campus'),str(HERE)]
from arena_play import C,Y,FLOOR,DECK
from check import tri,apply,shaft
from field import fit
from geometry import read_model,GRID
from gym_frame import point
from photogates import command
from visibility import hits


def run(model,out=None,tool=None,spp=4):
    meta,read=read_model(model)
    parts={p['key']:p for p in meta['parts'] if 30 in p['tags']}
    count=Counter()
    heads=[]
    for key,p in parts.items():
        if not key.startswith('gym_seats_'):continue
        v,f,ma,poses=read(p)
        assert len(poses) and .84<v[:,2].max()<.88
        for pose in poses:
            heads.extend(apply(np.array([[-.072,j*.54,1.156] for j in (-1.5,-.5,.5,1.5)]),pose))
            count[key]+=4
    assert len(heads)==960
    v,f,ma,poses=read(parts['gym_tiers'])
    mats=[y[0] for y in meta['materials']]
    piers=f[ma==mats.index('alabaster')]
    tops=v[piers][np.all(abs(v[piers,2]-v[piers,2].max(1,keepdims=True))<1.e-5,axis=1)]
    tops=tops[tops[:,:,2].mean(1)>3.]
    assert len(tops)==10
    cover=DECK-tops[:,:,2].mean(1)
    assert np.min(cover)>.26 and np.max(cover)<.29
    v,f,ma,poses=read(parts['gym_baskets'])
    base=np.array(point(0.,0.,0.))
    b=np.array([[cos(GRID),-sin(GRID),0.],[sin(GRID),cos(GRID),0.],[0.,0.,1.]])
    rings=v[np.unique(f[ma==mats.index('amber')])]
    # Exclude the rectangular mounting plate, even where its leading
    # edge projects slightly into the annulus.
    rings=rings[np.abs(np.linalg.norm(rings[:,:2],axis=1)-.244)<1.e-5]
    assert all(abs(np.abs(rings[:,:2]).max(0)-.244)<.0001)
    rim=[]
    for pose in poses:
        verts=(apply(rings,pose)-base)@b
        centre=(verts[:,:2].max(0)+verts[:,:2].min(0))*.5
        rim.append([*centre,verts[:,2].max()-FLOOR])
    assert np.max(abs(np.array(rim)-[[C,Y-12.425,3.05],[C,Y+12.425,3.05]]))<.0002
    v,f,ma,poses=read(parts['gym_netting'])
    nets=len(poses)
    edge=v[np.unique(f[ma==mats.index('white')])]
    middle=edge[abs(edge[:,0])<.003]
    assert len(poses)==8 and abs(middle[:,2].max()-1.524)<.001
    v,f,ma,poses=read(parts['gym_shuttle'])
    lines=v[np.unique(f[ma==mats.index('white')])]
    assert np.max(abs(np.ptp(lines[:,:2],axis=0)-[6.1,13.4]))<.0003
    # The entire perimeter and middle of both painted floors.
    floor=[]
    for key in ('gym_parquet','gym_arena','gym_training','gym_shuttle'):
        v,f,ma,poses=read(parts[key])
        for pose in poses:floor.append(((apply(v,pose)-base)@b)[tri(f)])
    up=shaft(np.vstack(floor),(-29.,-51.,18.,51.))
    residual=[]
    for sign in (-1,1):
        for x in np.linspace(C-9.755,C+9.755,24):
            for y in np.linspace(-16.492,16.492,35):
                h=up(x,sign*Y+y)
                assert len(h)
                residual.append(abs(h[-1]-FLOOR))
    assert max(residual)<.008
    # Exclude faces entirely outside the convex envelope of the rays.
    compact={}
    for key,p in parts.items():
        v,f,ma,poses=read(p)
        if len(poses)>1:continue
        if np.linalg.norm(poses[0,:2]-base[:2])>.002:continue
        xyz=v[f]
        keep=((xyz[:,:,2].min(1)<=5.1)&(xyz[:,:,2].max(1)>=.05)&
              (xyz[:,:,1].max(1)>=15.)&(xyz[:,:,1].min(1)<=46.)&
              (xyz[:,:,0].min(1)<=C+21.)&(xyz[:,:,0].max(1)>=C-21.))
        if keep.any():compact[key]=(v,f[keep],ma[keep],poses)
    for key in list(count)+['gym_baskets']:compact[key]=read(parts[key])
    scene=dict(meta,parts=[parts[key] for key in compact])
    sights={}
    for name,y,h in [('floor',Y,.113),('north',Y+12.425,3.123),('south',Y-12.425,3.123)]:
        rows=hits(scene,lambda p:compact[p['key']],point(C,y,h),heads,pad=.035)
        hidden=Counter(r['part'] for r in rows if r['blocked'])
        sights[name]=dict(all=len(rows),hidden=hidden,clear=len(rows)-sum(hidden.values()))
        print(name,sights[name])
        assert not hidden
    return dict(seats=count,rim_m=np.round(rim,5).tolist(),nets=nets,
                piers=len(cover),cover_m=round(float(min(cover)),4),
                floor_n=len(residual),residual_m=round(float(max(residual)),5),sights=sights,g09=fit(model))


if __name__=='__main__':
    command(run)
