"""Check the rail in 3D and the ceiling against the actual folded top of the slab.

Intersect projected triangles in pairs. The vertical difference of two
affine faces takes its extreme on a vertex of their common polygon.
Include vertices made where edges cross, not only original vertices.
"""
from argparse import ArgumentParser
from pathlib import Path
import sys

import numpy as np
import shapely as sh

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from bend_stage import verify,read,digest,require,PARENT
from bend_inner import LINING
from bend_shape import JOIN,BACK,POSTS,SECTIONS,centre,high
from slot_form import DECK
from revision import model,write,checked
from check import tri,shaft

WINDOW=(-8.79,-JOIN,1.,-BACK)


def faces(pair,key,types):
    data,get=pair
    v,f,m,t=get(key)
    require(len(t)==1 and np.all(t[0,:3]==0) and t[0,4]==1.,'local frame')
    names=[k[0] for k in data['materials']]
    take=np.isin(m,[names.index(k) for k in types])
    points=v[tri(f[take])].astype(float)
    x,y,X,Y=WINDOW
    return points[((points[:,:,:2].max(1)>[x,y])&
                   (points[:,:,:2].min(1)<[X,Y])).all(1)]


def top(t):
    a,b,c=t.transpose(1,0,2)
    n=np.cross(b-a,c-a)
    pts=t[(n[:,2]>1.e-9)]
    args=np.concatenate([pts[:,:,:2],np.ones((len(pts),3,1))],axis=2)
    height=np.linalg.solve(args,pts[:,:,2:])[:,:,0]
    return sh.polygons(pts[:,:,:2]),height


def gap(deck,lining):
    roof,z=top(faces(deck,DECK,['stone']))
    panel,h=top(faces(lining,LINING,['paper','oak','anodized','light','white']))
    # Clip at the ends of the refit, where the original sections take over.
    bound=sh.box(*WINDOW)
    i,j=sh.STRtree(roof).query(panel,predicate='intersects')
    clips=sh.intersection(sh.intersection(panel[i],roof[j]),bound)
    valid=sh.area(clips)>1.e-10
    i,j=i[valid],j[valid]
    xy,source=sh.get_coordinates(clips[valid],return_index=True)
    a=z[j[source]]-h[i[source]]
    delta=np.einsum('ij,ij->i',a,np.c_[xy,np.ones(len(xy))])
    require(np.isfinite(delta).all() and len(delta)>3200,'face contacts')
    loc=int(np.argmin(delta))
    return dict(at=xy[loc].tolist(),minimum_m=float(delta[loc]),
                points=len(delta),overlaps=len(i),above=int((delta<-.0001).sum()))


def probe(pair,steel=True,knuckles=False):
    pitch=np.linspace(BACK+.001,JOIN-.001,1541)
    stations=np.r_[pitch,-POSTS[:,1],SECTIONS[1:-1]]
    # The old handrail ends square to the slope, on the OTHER asset.
    # At d=68.001 a ray strikes its steel top before the toe of the
    # aluminium cap. Do not claim the aluminium alone spans the joint.
    beams=[faces(pair,DECK,['alum'])]
    if steel:beams.append(faces(pair,'ridge_slot',['steel']))
    if knuckles:
        stations=np.unique(np.clip(np.add.outer(SECTIONS,np.linspace(-.012,.012,241)),
                                   BACK,JOIN))
    query=shaft(np.concatenate(beams),WINDOW)
    heights=[]
    valid=[]
    missing=[]
    for d in stations:
        hits=query(centre(d),-d)
        if not len(hits):missing.append(float(d))
        else:
            heights.append(float(hits.max()-high(d)))
            valid.append(float(d))
    return dict(tested=len(stations),missing=len(missing),examples=missing[:5],
                error_m=max(map(abs,heights),default=None),
                at=valid[int(np.argmax(np.abs(heights)))] if valid else None,
                offset_m=[min(heights,default=None),max(heights,default=None)])


def check(site,prior,folder,out):
    require(digest(prior/'campus.json')==PARENT,'previous')
    before=model(site,prior)
    current=verify(site,folder)
    spacing=[gap(current,k) for k in (before,current)]
    print('lining',spacing,flush=True)
    guards=[probe(pair) for pair in (before,current)]
    print('cap',guards,flush=True)
    toe=probe(current,steel=False)
    bends=probe(current,knuckles=True)
    print('toe',toe,'joints',bends,flush=True)
    require(spacing[0]['above']>0 and spacing[1]['above']==0
            and spacing[1]['minimum_m']>.03,'overhead')
    require(guards[0]['missing']>1300 and guards[1]['missing']==0
            and guards[1]['error_m']<.002,'guard line')
    require(toe['error_m']>.024 and abs(toe['at']-68.001)<1.e-6,'edge of cap')
    require(bends['missing']==0 and bends['error_m']<.005,'joint dips')
    doc=checked(dict(lining=spacing,guards=guards,aluminium=toe,joints=bends,
                     prior=read(prior/'assembly.json'),
                     assembly=read(folder/'assembly.json'),code=digest(Path(__file__))))
    write(out,doc)
    require(read(out)==doc,'readback')
    print('shell',digest(out),flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for key in ('site','prior','folder','out'):cli.add_argument(key,type=Path)
    check(**vars(cli.parse_args()))
