"""Optional near-eye shoots for the low, repeated crowns by the field.

Each angular four-corner leaf stands for one end shoot in the earlier
survey. Preserve woody branches above it and all of the campus poses.
Replace only the lower silhouettes with a petiole and folded blades.
"""
from math import cos,sin
from pathlib import Path
import random
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from garden_solids import blank,geom,join,trim,extract,require

KEY='leaf_3_lspec'
LEVEL=3.1


def unit(x):
    n=float(np.linalg.norm(x))
    require(n>1.e-6,'degenerate shoot')
    return x/n


def blade(m,p,q,side,color,rng):
    length=float(np.linalg.norm(q-p))
    axis=unit(q-p)
    normal=unit(np.cross(side,axis))
    span=unit(np.cross(axis,normal))
    if normal[2]<0:normal=-normal
    width=length*rng.uniform(.188,.251)
    fold=rng.uniform(.105,.30)
    arc=length*rng.uniform(.048,.137)
    skew=rng.uniform(-.27,.27)*width
    tip=rng.uniform(-.14,.14)*length
    stations=[(.20,.68),(.44,1.),(.70,.78),(.88,.33)]
    points=[p]
    for u,w in stations:
        belly=4*u*(1-u)
        middle=p+u*(q-p)+normal*belly*arc+skew*belly*span
        v=width*w
        for sign in (-1,0,1):
            points.append(middle+v*sign*(span+tip*u*normal/length)+normal*v*fold*abs(sign))
    points.append(q)
    faces=[(0,1,2),(0,2,3)]
    for i in (1,4,7):
        faces.extend([(i,i+3,i+4,i+1),(i+1,i+4,i+5,i+2)])
    faces.extend([(10,13,11),(11,13,12)])
    m.index(m.verts(points),faces,color)


def shoot(m,four,color,rng):
    root,b,tip,d=four
    axis=unit(tip-root)
    width=.5*np.linalg.norm(b-d)
    reach=np.linalg.norm(tip-root)
    lateral=unit(b-d-axis*((b-d)@axis))
    lift=unit(np.cross(lateral,axis))
    if lift[2]<0:lift=-lift
    sprig=root+(tip-root)*.63
    length=min(.0026,.008*reach)
    m.tube('bark',root,sprig,length,length*.43,4,False)
    # Individual leaves alternate along a real twig. The rounded sides
    # and lifted midline stay visible as the camera passes underneath.
    shades=(color,color,color,'green','linden','flax','gan')
    for j,(start,end) in enumerate(zip((.10,.20,.35,.48,.63),(.35,.51,.64,.78,.98))):
        sign=(-1 if j%2 else 1) if j<4 else .14
        p=root+start*(tip-root)
        q=root+end*(tip-root)+lateral*width*sign*rng.uniform(.79,1.08)
        q+=lift*rng.uniform(-.14,.13)*reach
        angle=rng.uniform(-.88,.88)
        side=lateral*cos(angle)+lift*sin(angle)
        if j<4:side=side-.47*axis*sign
        blade(m,p,q,side,rng.choice(shades),rng)


def sprigs(row,level=LEVEL):
    v,f,m,t=row
    ids=np.flatnonzero((m!=geom.COLOR['bark'])&(v[f,2].min(axis=1)<level))
    require(len(ids)>=11 and 184 in ids and 0<level<=3.42,'low shoot coverage')
    require((f[ids,2]!=f[ids,3]).all(),'expected four-corner leaves')
    model=blank(KEY)
    for i in ids:
        shoot(model,v[f[i]].astype(float),geom.NAMES[int(m[i])],random.Random(87318+int(i)))
    added=extract(model)
    require(len(added[0])==len(ids)*78 and len(added[1])==len(ids)*54,'leaf structure')
    mask=np.ones(len(m),bool)
    mask[ids]=False
    a=trim(row,mask)
    b=join(a,(*added[:3],t))
    changed=b[0][len(a[0]):]
    box=changed.reshape(-1,78,3)
    low=v[f[ids]].min(axis=1)
    high=v[f[ids]].max(axis=1)
    movement=np.maximum(box.max(axis=1)-high,low-box.min(axis=1))
    bound=float(np.maximum(0,movement).max())
    require(bound<.125 and np.array_equal(b[-1],t) and np.isfinite(b[0]).all(),'extension')
    return b,dict(key=KEY,first=int(ids[0]),last=int(ids[-1]),shoots=len(ids),
                  limit=level,projected_extension_m=bound,instances=len(t),
                  profile=box[np.flatnonzero(ids==184)[0]].min(axis=0).tolist())
