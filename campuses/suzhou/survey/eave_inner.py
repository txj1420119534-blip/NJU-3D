"""Continue the two-metre truss rhythm down to the round lamp line.

A21 and A26 show the inner obliques running down past the visible roof
edge. This provisional liner leaves the garden-facing glass untouched.
"""
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import eave_channel as channel
from eave_mesh import inset,section,translated,lerp,roof
from garden_solids import join,blank,extract,geom
from revision import require
from check import tri

FIRST=74
LAST=108


def rib(q):
    x,y,z=q['x'],q['y'],q['z']
    base=(4.526,y,roof.fascia(q['d'],q['h'])-.112)
    bend=(x+.169,y,q['under']-.115)
    head=inset((x,y,z))
    require(head[2]>bend[2]+.31 and bend[2]>base[2]+.19,'rib span')
    return base,bend,head


def web(part,a,b,far):
    for j in range(2):
        x,y=a[j:j+2]
        u,v=b[j:j+2]
        m,n=lerp(x,u,.5),lerp(y,v,.5)
        part.beam('anodized',x,y,.074,.117)
        part.beam('steel',m,n,.046,.108)
        if far:part.beam('anodized',u,v,.074,.117)
        if j==0:part.beam('iron',y,v,.059,.086)
        for start,end in ((x,n),(m,v)):
            part.beam('iron',start,end,.074,.119)
            foot=lerp(start,end,.06)
            toe=lerp(start,end,.944)
            # Offset the blade towards the open room. Keep the low end
            # of the first blade above the side lights.
            dx,dz=(.041,-.049) if not j else (.06,-.044)
            P=translated(foot,dx,dz,-.016)
            Q=translated(toe,.183 if j else .148,-.198 if j else -.278,-.184)
            part.poly('alum',[foot,P,Q,toe])
            part.beam('steel',P,Q,.039,.049)


def extend(row):
    v,f,m,t=row
    palette=geom.COLOR
    ids=(((v[f,1].min(1)>=-LAST-.0001)&(v[f,1].max(1)<=-FIRST+.0001))&
         np.isin(m,[palette['paper'],palette['white']]))
    require(ids.sum()==LAST-FIRST,'inner plates')
    tags=m.copy()
    tags[ids]=palette['alum']
    part=blank(channel.GUTTER)
    for d in range(FIRST,LAST,2):
        a,b=map(channel.profile,(d,d+2))
        web(part,rib(a),rib(b),d+2==LAST)
    extra=extract(part)
    points,faces,_,_=extra
    a,b,c=points[tri(faces)].astype(float).transpose(1,0,2)
    areas=np.linalg.norm(np.cross(b-a,c-a),axis=1)*.5
    require(areas.min()>1.e-8 and points[:,0].min()>4.46 and points[:,0].max()<5.9,
            'web envelope')
    stats=dict(first=FIRST,last=LAST,faces=len(faces),plates=int(ids.sum()),
               area=float(areas.min()),bounds=[points.min(0).tolist(),points.max(0).tolist()])
    return join((v,f,tags,t),extra),stats
