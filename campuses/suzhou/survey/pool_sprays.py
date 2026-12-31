"""Additional boughs for the first tree after the glass bridge.

The six attachment heights refer to this tree, not the entire species.
All nodes are in local X, Y, Z metres relative to the centre of the root.
"""
from math import atan2
from pathlib import Path
from random import Random
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from pool_walk import AXES
from garden_solids import blank,extract
from hill_canopy import BASE,TO
from revision import require
from canopy import bough
from geometry import lerp
from check import tri,apply

KEY='leaf_bridge_lspec'
# (branch height, fork node, [twig cluster centre and scale]).
LIMBS=[
 (3.79,(.482,-.624,4.734),[(1.07,-1.075,5.935,.535),(.79,-1.472,5.433,.427),(1.36,-.191,6.412,.348)]),
 (2.174,(.798,-.433,2.939),[(1.738,-.602,3.984,.491),(1.295,-.596,4.075,.406)]),
 (2.341,(.287,-.992,3.125),[(.668,-1.818,3.899,.441),(1.38,-1.46,4.492,.45)]),
 (2.784,(.883,.543,3.466),[(1.744,.917,4.437,.481),(.827,.635,3.87,.371)]),
 (3.223,(-.524,-.639,4.833),[(-.705,-1.128,6.087,.432),(-1.18,-.887,5.355,.431)]),
 (2.72,(-1.118,-.382,3.286),[(-2.066,-.233,4.627,.314)])]


def upper(stem):
    m=blank(KEY)
    for i,(height,node,tips) in enumerate(LIMBS):
        sel=np.flatnonzero((stem[:,0,2]<height)&(stem[:,1,2]>height))
        require(len(sel)==1,'stem span')
        a,b=stem[sel[0]]
        join=lerp(a,b,(height-a[2])/(b[2]-a[2]))
        m.tube('bark',join,node,.044,.027,n=7)
        for k,(x,y,z,size) in enumerate(tips):
            head=x,y,z
            m.tube('bark',node,head,.031,.011,n=5)
            phi=atan2(y-node[1],x-node[0])
            colour=('box','gan','green') if z<4.99 else ('gan','green','linden')
            bough(m,node,head,phi,size,colour,Random(7359+i*73+k*149),2)
    return extract(m)[:3]


def grow(get):
    v,f,m,t=get(TO)
    require(len(t)==12 and len(f)==7870,'specimen')
    pose=t[-1]
    points=apply(v,pose)@AXES
    # First four tubes in the real asset are the seven-sided stem.
    # Derive joins from the rings, including local lean and scale.
    rings=(points[:56]-BASE).reshape(4,2,7,3)
    axis=rings.mean(2)
    require(np.max(abs(axis[1:,0]-axis[:-1,1]))<1.e-6 and
            np.max(abs(axis[:,1,2]-[1.1387,1.8925,3.0071,4.7594]))<.0001,'rings')
    w,g,n=upper(axis)
    # Keep the actual prototype coordinates of the old trunk and leaves.
    # Invert the placement of this instance for the additional boughs only.
    q=apply((w+BASE)@AXES.T-pose[:3],[0.,0.,0.,-float(pose[3]),1./pose[4]]).astype('<f4')
    rebuilt=apply(q,pose)@AXES
    delta=np.linalg.norm(rebuilt-w-BASE,axis=1)
    a,b,c=rebuilt[tri(g)].transpose(1,0,2)
    area=np.linalg.norm(np.cross(b-a,c-a),axis=1)*.5
    require(min(area)>1.e-6 and delta.max()<.000003 and
            points[:,2].max()>rebuilt[:,2].max() and w[:,2].min()>2.1,'new bough')
    tree=(np.vstack((v,q)),np.vstack((f,g+len(v))),np.r_[m,n],t[-1:].copy())
    stats=dict(forks=len(LIMBS),clusters=sum(len(row[2]) for row in LIMBS),
               source=TO,source_faces=len(f),extra_faces=len(g),extra_triangles=len(area),
               min_area=float(min(area)),position_error=float(delta.max()),
               high=float(max(points[:,2])-BASE[2]),low=float(w[:,2].min()))
    return tree,stats
