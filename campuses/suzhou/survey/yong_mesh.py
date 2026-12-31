"""Three individually oriented south walls at Yong. Keep each ground-floor asset."""
from copy import deepcopy
from math import radians
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from revision import require,checked
from garden_solids import extract,trim,join,geom
from residence_sets import record
import ren
from ren_frame import site
import loggia_mesh as earlier
import loggia_panels as bay
import yong_fit as fit
from yong_fit import CAP,FIRST,PITCH,STEP,HEAD,SHAFT,SPAN,OPEN,WIDTH,sign

GRADE=earlier.GRADE
GROUP=earlier.GROUP
FRONT='room_24_bay_'
FAN='room_24_fan'


def block(i):
    return 'dorm_24_'+chr(97+i)


def extents(i):
    _,x,y,w,d,_,floors,n,roof=ren.YONG[i]
    require(n==floors==10 and w==WIDTH[i] and CAP==roof,'Yong outline')
    return x,y,w/2,d/2


def angle(i):
    return radians(ren.YONG[i][5])


def origin(i):
    x,y,w,d=extents(i)
    dx,dy=ren.rotate(0.,-d,angle(i))
    return x+dx,y+dy


def centre(i,j):
    return FIRST[i]+j*PITCH-extents(i)[2]


def sill(i,r):
    return CAP-(HEAD[i]+STEP*r+OPEN) if r>=0 else CAP-bay.FAN-bay.TOP


def original(data,get):
    s=geom.Scene()
    park=SimpleNamespace(local=lambda *a,**kw:None)
    kit=ren.kit(s,24)
    for i,row in enumerate(ren.YONG):
        with record(s,24,chr(97+i),row[0]):ren.tower(s,park,24,row,kit,i)
    for p in s.parts:
        require(all(np.array_equal(a,b) for a,b in zip(get(p.key),extract(p),strict=True)),p.key)
    for k,prior in s.meta['residence_sets'].items():
        # Extra public desks and shop signs are registered later.
        final=data['meta']['residence_sets'][k]['ranges']
        require(all(final[key]==v for key,v in prior['ranges'].items()),k)
    require(len(s.parts)==13,'previous assets')


def keep(old,i):
    """Remove just the two outer packing strips and the south vent return."""
    _,_,w,d=extents(i)
    s=geom.Scene()
    cut=ren.part(s,'cut','cut')
    for side in (-1,1):
        gap=w-ren.PITCH*5-(.298 if side==1 and i==2 else 0.)
        u=side*(ren.PITCH*10+gap)*.5
        cut.box('ivory',u,-d+.771,(CAP+ren.FIRST)*.5,gap,1.6,CAP-ren.FIRST)
    z=ren.FIRST+ren.STEP*10
    cut.box('shell',0.,-d+.251,(CAP+z+2.78)*.5,2*w,.641,CAP-z-2.78)
    v,f,m,t=old
    a,b,c,_=extract(cut)
    needed=np.ones(len(f),bool)
    for j in range(3):
        x=a[j*8:(j+1)*8]
        starts=np.flatnonzero((v==x[0]).all(axis=1))
        start,=[k for k in starts if np.array_equal(v[k:k+8],x)]
        faces=((f>=start)&(f<start+8)).all(1)
        require(np.array_equal(f[faces]-start,b[j*6:j*6+6]-j*8) and
                np.array_equal(m[faces],c[j*6:j*6+6]),'strip not found')
        needed[faces]=False
    require((~needed).sum()==18 and v[f[~needed],2].min()>GRADE,'ground floor safety')
    return trim(old,needed)


def reshape(item,vent=False):
    """Stretch one bay to local pitch, reversing the service row only."""
    v,f,m,t=extract(item)
    v=v.copy()
    v[:,0]*=(-1 if vent else 1)*PITCH/bay.PITCH
    if vent:
        require(np.all(f[:,2]!=f[:,3]),'quad service wall')
        f=f[:,[0,3,2,1]].copy(order='C')
    else:
        v[:,2]*=STEP/bay.STEP
        # Keep a pale face over the vent and a deep, shaded interior.
        m=m.copy()
        m[m==geom.COLOR['claret']]=geom.COLOR['charcoal']
        m[m==geom.COLOR['jade']]=geom.COLOR['graphite']
        louvers=(m==geom.COLOR['mist'])&(v[f,1].max(1)<-.02)
        require(louvers.sum()==6,'vent face')
        m[louvers]=geom.COLOR['cloud']
    return v,f,m,t


def jambs(p,i):
    _,_,w,d=extents(i)
    wall=bay.Frame(p,-w,-d,0.).box
    width=2*w
    l,r=FIRST[i]-PITCH*.5,FIRST[i]+9.5*PITCH
    a,b=SHAFT[i]-.5*SPAN,SHAFT[i]+.5*SPAN
    top=CAP-HEAD[i]
    low=sill(i,9)
    join_height=sill(i,0)+STEP
    require(0<a<b<l<r<width and GRADE<low<top<join_height<sill(i,-1),'wall bands')
    for x,X,z,Z in [(0.,a,GRADE,CAP),(b,l,GRADE,CAP),(a,b,top,CAP),
                    (a,b,GRADE,low),(r,width-(.298 if i==2 else 0.),GRADE,CAP),
                    (l,r,join_height,sill(i,-1)),(l,r,GRADE,low)]:
        wall('ivory',x,X,bay.FOIL,bay.BACK,z,Z)
    # Stepped recess reveals and vertical glazing. Internal landings
    # are a depth cue only. Dwelling interiors have not been surveyed.
    wall('alabaster',a-.164,a,bay.BACK,1.9,low,top)
    wall('alabaster',b,b+.124,bay.BACK,1.9,low,top)
    wall('inside',a,b,.942,1.801,low,top)
    wall('graphite',a,b,.833,.919,low,top)
    for x in (a+.043,a+.41,b-.043):
        wall('iron',x-.038,x+.038,.781,.87,low,top)
    for k in range(10):
        z=sill(i,k)
        wall('ink',a,b,.641,.837,z,z+.268)
        wall('alloy',a,b,.606,.735,z+.211,z+.262)
        wall('steel',a,b,.711,.877,z+1.81,z+1.874)
    # Seal the pier behind the edge strips without losing the deep slot.
    wall('base',0.,a-.164,bay.BACK,1.88,GRADE,CAP)
    wall('base',r,width-(.298 if i==2 else 0.),bay.BACK,1.88,GRADE,CAP)
    wall('alabaster',a-.164,b+.055,bay.BACK,1.22,top,top+.159)
    wall('pearl',a-.105,b+.057,.005,1.02,low-.084,low)


def build(data,get,attrs):
    original(data,get)
    s=geom.Scene()
    shared=[]
    for k in range(4):
        p=s.part(GROUP,FRONT+str(k),'勇园 · 凹阳台',proto=True,tags=(24,))
        bay.balcony(p,(-1,1)[k//2],bool(k%2))
        shared.append(p)
    fan=s.part(GROUP,FAN,'勇园 · 服务层',proto=True,tags=(24,))
    bay.vent(fan)
    result={}
    sets=deepcopy(data['meta']['residence_sets'])
    groups=[]
    for i in range(3):
        tag=block(i)
        x,y,w,d=extents(i)
        phi=angle(i)
        p=ren.part(s,tag,tag,x,y,phi,(24,))
        jambs(p,i)
        result[tag]=join(keep(get(tag),i),extract(p))
        # The roof generator is common to Ren and Yong. Apply the same
        # parapet retreat using this wing's length and eave height.
        with patch.object(earlier,'extents',extents),patch.object(earlier,'CAP',CAP):
            result[tag+'_roof']=earlier.roof(get(tag+'_roof'),i)
        ranges=sets[tag]['ranges']
        start={p.key:len(p.transforms) for p in [*shared,fan]}
        ids=[]
        for j in range(10):
            dx,dy=ren.rotate(centre(i,j),-d,phi)
            pos=site(x+dx,y+dy)
            fan.add(*pos,sill(i,-1),ren.THETA+phi)
            for r in range(10):
                # Selected darker recesses at alternating depths, repeating
                # the pattern on the hidden lower two storeys.
                deep=((2*r+3*j+i)%7 in (0,2,5))
                k=(2 if sign(r)>0 else 0)+int(deep)
                item=shared[k]
                ids.append([r,j,k,len(item.transforms)])
                item.add(*pos,sill(i,r),ren.THETA+phi)
        for p in [*shared,fan]:
            beg,end=start[p.key],len(p.transforms)
            require(end>beg,'instance range')
            ranges[p.key]=[beg,end]
        groups.append(dict(tower=tag,rows=ids,angle_deg=ren.YONG[i][5],
                           existing_ground=True,existing_north=True))
    for p in shared+[fan]:result[p.key]=reshape(p,p is fan)
    attrs.update(residence_sets=sets,yong_front=checked(dict(blocks=groups,
                 scale=fit.gauge(),estimate=True,controls=fit.SHA)))
    return result
