"""Diagonal joints, vent sashes and the shallower fascia above the long garden.

Construct the glass in the local d,z elevation. The sill follows the exact
piecewise linear crest, with the head of each bridge cut out. Each pair of
seam indices labels one light. Clip that light at changes in the silhouette.
Make a separate physical sash for selected complete, unshaded lights.
"""
from math import ceil,floor,sin,cos,radians
from pathlib import Path
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from hinge_section import X,Z,HEAD,plane,section,LONG,SHORT as MEASURED,CAP_X,CAP_Z,require
from eave_mesh import roof,ridge,lerp

START,END=22.,139.54
LIPS=sorted([(-y-roof.HALF,-y+roof.HALF) for y,_ in roof.LINKS])
DOOR=roof.BRIDGE_HEAD+.038
# Shift this family by 3 mm along d. Otherwise the crossing at d=26
# clips a 3.34e-10 m² triangle from a light at the end of a bay.
SHORT=(*MEASURED[:2],MEASURED[2]+.003)


def foot(d):
    if d>=110.:return X,Z
    x,_,z=section(d,ridge.height(d))[2]
    return x,z


def stations():
    ticks=set(float(i) for i in range(22,140,2))
    for a,b in LIPS:ticks.update([a,b])
    ticks.add(END)
    ticks=sorted(ticks)
    for d,D in zip(ticks,ticks[1:]):
        # At the bridge lips use the head as lower boundary only in
        # the open bay. The neighbouring panels end at the jambs.
        x,h=foot(d)
        y,H=foot(D)
        opening=any(a<(d+D)*.5<b for a,b in LIPS)
        if opening:
            x=y=plane(DOOR)
            h=H=DOOR
        yield d,D,x,y,h,H,opening


def basis(i,j):
    """Corner at the intersection of the two sloping joints."""
    a,p,b=LONG
    c,q,e=SHORT
    u=b+i*p
    v=e+j*q
    rise=(v-u)/(a-c)
    return u+a*rise,Z+rise


def indices(d,D,z):
    # Increasing d and increasing z span a positively oriented plane.
    def index(line):
        g,p,b=line
        v=[(u-g*(h-Z)-b)/p for u in (d,D) for h in (z,HEAD)]
        return range(floor(min(v)),ceil(max(v)))
    for i in index(LONG):
        for j in index(SHORT):
            yield i,j,[basis(i,j),basis(i+1,j),basis(i+1,j+1),basis(i,j+1)]


def crop(poly,edge):
    """Half-plane intersection including one exact copy of every corner."""
    q=[]
    if not poly:return q
    a=poly[-1]
    s=edge(*a)
    for b in poly:
        t=edge(*b)
        if (s>0. and t<0.) or (s<0. and t>0.):
            f=s/(s-t)
            q.append((a[0]+f*(b[0]-a[0]),a[1]+f*(b[1]-a[1])))
        if t>=0.:q.append(b)
        a,s=b,t
    return q


def area(a):
    return .5*sum(u*y-x*v for (u,v),(x,y) in zip(a,a[1:]+a[:1]))


def front(skin,tags,key,corners):
    if len(corners)==4 or len(corners)==3:
        tags.append([len(skin.mat),*key])
        skin.poly('veilglass',corners)
        return
    for p,q in zip(corners[1:],corners[2:]):
        tags.append([len(skin.mat),*key])
        skin.poly('veilglass',[corners[0],p,q])


def active(i,j,poly,base):
    if (7*i+11*j)%17 not in (1,4):return False
    # Keep the inside hinges well clear of deck edges, ribs and doors.
    d=np.array([a for a,b in poly])
    h=np.array([b for a,b in poly])
    if min(d)<72.1 or max(d)>138.9 or max(h)>HEAD-.19:return False
    for a,b in LIPS:
        if min(d)<b+.3 and max(d)>a-.3:return False
    if min(h)<14.05:return False
    z=np.interp(d,*base)
    return float(min(h-z))>.41


def sash(skin,frame,key,poly,tags):
    """Rotate a complete panel around its upper oblique bar. Retain two stays."""
    flat=np.array([(plane(h),-d,h) for d,h in poly])
    mid=flat.mean(0)
    points=mid+(flat-mid)*.953
    u=points[3]-points[0]
    u/=np.linalg.norm(u)
    a=radians(7.+(key[0]+key[1])%3*2.5)
    v=points-points[0]
    shift=np.cross(u,v)
    if shift[1,0]>0:a=-a
    raised=points[0]+cos(a)*v+sin(a)*shift+(1.-cos(a))*np.outer(v@u,u)
    raised[:,0]-=.033
    for p,q in zip(raised,np.roll(raised,-1,axis=0),strict=True):
        frame.beam('anodized',p,q,.052,.065)
    for j in (1,2):
        a,b=flat[j],raised[j]
        frame.beam('alum',a,b,.032,.027)
        frame.beam('steel',lerp(flat[j],flat[(j-1 if j==1 else j+1)],.274),b,.021,.036)
    for j in (0,3):
        frame.beam('steel',flat[j],raised[j],.065,.052)
    # Render the open sash itself. Omit the fixed pane in its actual hole.
    front(skin,tags,(*key,1),raised.tolist())
    return float((flat-raised)[:,0].max())


def standing(skin,frame):
    tags=[]
    vents={}
    lights=set()
    clipped=0
    total=0.
    covered=0.
    edges=[0,0]
    spans=list(stations())
    d0=[(s[0],s[4]) for s in spans if not s[-1]]+[(END,Z)]
    base=np.array(d0).T
    for d,D,x,y,h,H,opening in spans:
        def low(t):return h+(H-h)*(t-d)/(D-d)
        def point(t,z):
            # Keep the existing north calotte and meet the uniform upper jamb.
            b=x+(y-x)*(t-d)/(D-d)
            return b+(plane(HEAD)-b)*(z-low(t))/(HEAD-low(t)),-t,z
        bounds=[lambda t,z:t-d,lambda t,z:D-t,lambda t,z:z-low(t),lambda t,z:HEAD-z]
        total+=(D-d)*(HEAD-(h+H)*.5)
        for i,j,poly in indices(d,D,min(h,H)):
            q=poly
            for side in bounds:q=crop(q,side)
            if len(q)<3:continue
            s=area(q)
            require(s>1.e-7,('clipped panel area',i,j,d,s))
            covered+=s
            lights.add((i,j))
            clipped+=1
            corners=[point(*p) for p in q]
            if active(i,j,poly,base):
                if (i,j) not in vents:vents[i,j]=sash(skin,frame,(i,j),poly,tags)
            else:front(skin,tags,(i,j,0),corners)
            # Emit the lower-index side of each family once, including
            # all pieces lying across a change of the lower stepped datum.
            for r,(g,p,b),key in [(0,LONG,i),(1,SHORT,j)]:
                check=[abs(t-g*(z-Z)-b-p*key)<1.e-7 for t,z in q]
                for k,hit in enumerate(check):
                    if hit and check[k-1]:
                        u,v=corners[k-1],corners[k]
                        if np.linalg.norm(np.subtract(u,v))<.003:continue
                        if r:frame.beam('steel',u,v,.022,.026)
                        else:
                            frame.beam('anodized',u,v,.052,.054)
                            frame.beam('steel',*(tuple([a+.079,b0,c]) for a,b0,c in (u,v)),
                                       .111,.064)
                        edges[r]+=1
        if not opening:
            frame.beam('steel',point(d,h),point(D,H),.069,.099)
    require(abs(covered-total)<.00001 and min(edges)>200 and len(vents)>4,'pane partition')
    return dict(area_m2=total,covered_m2=covered,lights=len(lights),bars=edges,clipped=clipped,
                vents=[[i,j,t] for (i,j),t in sorted(vents.items())],panels=tags)


def doors(skin,frame):
    for d,D in LIPS:
        high=[(plane(DOOR),-u,DOOR) for u in (d,D)]
        low=[(X,-u,roof.BRIDGE_HEAD-.01) for u in (d,D)]
        frame.beam('anodized',*high,.09,.084)
        skin.poly('charcoal',[low[0],high[0],high[1],low[1]])
        for p,q in zip(low,high,strict=True):
            a=(X,p[1],Z+.009)
            frame.beam('charcoal',a,q,.16,.18)
            skin.poly('anodized',[a,p,q])
    for d in (START,END):
        x,z=foot(d)
        a,b=(x,-d,z),(plane(HEAD),-d,HEAD)
        c,e=(12.265,-d,z),(12.265,-d,HEAD)
        skin.poly('graphite',[a,c,e,b] if d==END else [a,b,e,c])
        frame.beam('anodized',a,b,.14,.17)
        frame.beam('steel',a,c,.15,.18)
        for h in (14.76,17.91,20.5):
            if h<=z:continue
            l=x+(plane(HEAD)-x)*(h-z)/(HEAD-z)
            frame.beam('steel',(l,-d,h),(12.292,-d,h),.075,.081)


def fascia(frame):
    # The main roof still leads to the taller folded south end. Add the
    # lower outside fascia and an inner weather return to the head beam.
    x,z=CAP_X,CAP_Z
    a,b=-END-.092,-START+.063
    frame.slab('steel',x,a,11.943,b,HEAD+.091,z-.048)
    frame.slab('alum',x,a-.019,11.95,b+.022,z-.05,z)
    frame.slab('iron',x+.012,a,12.107,b,HEAD+.041,HEAD+.102)
    frame.slab('grey_tile',11.899,a,12.061,b,z-.03,25.295)
    frame.slab('anodized',x-.003,a,x+.077,b,z-.108,z-.076)
    frame.beam('steel',(plane(HEAD),a,HEAD),(plane(HEAD),b,HEAD),.163,.108)
    for j in range(79):
        y=b-.11-1.502*j
        if y<a+.03:continue
        frame.box('slate',x-.006,y,(z+HEAD)*.5,.017,.012,z-HEAD-.193)


def south(skin,frame):
    """Reinstall the 21 treated south panes with their existing door cutout."""
    for d,D in zip([130,132,134,136,138],[132,134,136,138,END],strict=True):
        for j in range(5):
            if D<=134 and j<=1:continue
            z,H=(6.14+(Z-6.14)*k/5 for k in (j,j+1))
            a,b=(lerp((11.92,-d,6.14),(X,-d,Z),k/5) for k in (j,j+1))
            u,v=(a[0],-D,z),(b[0],-D,H)
            skin.poly('veilglass',[u,v,b,a])
            frame.beam('steel',a,b,.052,.082)
            frame.beam('iron',a,u,.061,.052)
        frame.beam('iron',(X,-d,Z),(X,-D,Z),.173,.209)


def clerestory(skin,frame):
    info=standing(skin,frame)
    doors(skin,frame)
    fascia(frame)
    south(skin,frame)
    return info
