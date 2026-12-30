"""Huqiu Avenue at the west car park. Local metres, north is local +y.

The three DTM ribbons keep their original sampling masks. Trim each at an
actual section and triangulate the common intersection with the same ends.
Road alignments © OpenStreetMap contributors, ODbL 1.0, see survey/NOTICE.txt.
"""
from math import sin,cos,hypot
from itertools import pairwise
import numpy as np
import shapely as sh

from geometry import AXIS,lerp
from terrain import fill
from road_frame import line,T,HALF
from garage_drive import pos,W,AVE

PARAM=(-11.6528668,.00058465196,.893932122,3.46010596,1.73578044)
GREY,RED=PARAM[3:]
ROADS=('east_inner','east_wood','cross_hill')
LAMPS=(17.,44.79,71.06,97.34,117.263)


def edge(d,p=PARAM):
    k,b,c=p[:3]
    return k+b*(d-100.)+c*(np.maximum(d-96.,0.)/32.)**2


def west(d,t=0.):
    """t=0 is the white dividing line. Positive values go towards the median."""
    return line(d,edge(min(128.,d))-GREY+t)


def rot(xy,a=-AXIS):
    c,s=cos(a),sin(a)
    return xy@np.array([[c,s],[-s,c]])


def fair(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)


def approach(key,A,N,lw,shoulder):
    """The original station sequence is retained, including the OSM nodes."""
    local=rot(A)
    x,y=local.T
    d=-y.copy()
    if key=='east_wood':
        # Move the seam, not the centre of the combined red and grey lanes.
        core=fair((d+7.)/23.)*fair((166.-d)/34.)
        d-=.885*fair((d-125.)/4.)*fair((134.-d)/4.)
        dx=edge(np.minimum(d,128.))-GREY
        x+=core*(line(d,dx)[0]-x)
        y[:]=-d
        A=rot(local,AXIS)
        slope=np.gradient(local,axis=0)
        side=np.c_[-slope[:,1],slope[:,0]]
        side/=np.linalg.norm(side,axis=1)[:,None]
        straight=(d>=14.)&(d<=128.4)
        side[straight]=[1.,0.]
        ln=side.copy()
        rn=side.copy()
        # In the measured area the transverse distances are normal to A12.
        # The section endpoints share a common local y.
        blend=fair((d+8.)/22.)*fair((204.-d)/34.)
        for lane,w in ((ln,GREY),(rn,RED)):
            lane*=(lw+(hypot(1.,T)*w-lw)*blend[:,None])
        ns=rot(side,AXIS)
        left,right=A+rot(ln,AXIS),A-rot(rn,AXIS)
        side={1:left+ns*shoulder,-1:right-ns*shoulder}
    else:
        if key=='cross_hill':
            mask=x>-129.
            blend=fair((x+129.)/15.)*fair((-x-88.534)/6.)
            new=-135.849-.045*(x+105.)
            y[mask]+=(blend*(new-y))[mask]
            A=rot(local,AXIS)
            # Symmetric chord for the part after the curb returns.
            slope=np.gradient(A,axis=0)
            fixed=np.c_[-slope[:,1],slope[:,0]]
            N[mask]=fixed[mask]/np.linalg.norm(fixed[mask],axis=1)[:,None]
        left,right=A+N*lw,A-N*lw
        side={1:left+N*shoulder,-1:right-N*shoulder}
    if key=='cross_hill':
        skip=np.flatnonzero((x[:-1]+x[1:])*.5>-109.44)
    else:
        m=(d[:-1]+d[1:])*.5
        skip=np.flatnonzero((m>128.31)&(m<144.311))
    assert len(skip) and np.all(np.diff(skip)==1)
    trim=[]
    for i in (skip[0],skip[-1]+1):
        section=rot(np.array([left[i],A[i],right[i]]))
        trim.append([tuple(row) for row in section])
    return A,left,right,side,set(skip),trim


def curve(a,b,c,d,n=14):
    out=[]
    for t in np.linspace(0.,1.,n+1):
        u,v,w=lerp(a,b,t),lerp(b,c,t),lerp(c,d,t)
        out.append(lerp(lerp(u,v,t),lerp(v,w,t),t))
    return out


def ribbon(m,mat,path,z,t):
    for a,b in pairwise(path):
        m.wall(mat,a,b,z-.144,z,t,.002)


def paint(m,mat,path,z,width):
    for a,b in pairwise(path):
        m.wall(mat,a,b,z-.014,z,width,.003)


def shoulder(m,c):
    # The luminous road edge is painted onto the inner lip of the stone.
    ribbon(m,'step',c,AVE+.009,.307)
    paint(m,'line',c,AVE+.011,.119)


def junction(net):
    """One polygon from five clipped road sections and the driveway mouth."""
    s=net.s
    p=s.part('09_roads','huqiu_apron','虎丘大道 | 两条车道和西坡交口',theta=AXIS)
    m=s.part('09_roads','huqiu_edge','虎丘大道 | 岛头与路缘',theta=AXIS)
    south,north=net.trim['east_inner'] # station order on this lane is northbound
    up,down=net.trim['east_wood']
    _,hill=net.trim['cross_hill']
    # Ends in traversal order. The east side of Huqiu uses left = west,
    # the west side uses left = east and the hill route uses left = south.
    nL,_,nR=north
    sL,_,sR=south
    uR,_,uL=up
    dR,_,dL=down
    hS,_,hN=hill
    nw=curve(uL,(uL[0]-.32,-131.563),(-108.481,-132.694),hN)
    sw=curve(hS,(-108.131,-138.672),(dL[0]+.273,-140.14),dL)
    ne=curve(nR,(nR[0]-.645,-131.934),(-81.986,-132.996),pos(-1.755,W))
    se=curve(pos(-1.755,-W),(-84.174,-140.014),(sR[0]+.547,-141.113),sR)
    cap=curve(uR,(uR[0]-.677,-133.581),(nL[0]-.637,-133.716),nL,22)
    tail=curve(sL,(sL[0]+.493,-139.653),(dR[0]+.277,-139.732),dR,22)
    boundary=ne+[pos(0,W),pos(0,-W)]+se+[south[1]]+tail+[down[1],dL]
    boundary+=sw[-2::-1]+[hill[1]]+nw[::-1]+[up[1]]+cap+[north[1]]
    shape=sh.Polygon(boundary)
    assert shape.is_valid and 180<shape.area<500,(shape.area,sh.is_valid_reason(shape))
    fill(p,'asphalt',shape,AVE)
    for q in (nw,sw,ne+[pos(0,W)],[pos(0,-W)]+se,cap,tail):
        shoulder(m,q)
    s.meta['huqiu']=dict(cuts=net.trim,outline=boundary,params=PARAM,
                         junction_area=shape.area,level=AVE)
    from huqiu_marks import parking,surface
    parking(s)
    surface(net,nw,sw)
    return shape
