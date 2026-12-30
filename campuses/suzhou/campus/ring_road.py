"""Survey correction to OSM w1596831415, southern segment only.
© OpenStreetMap contributors, ODbL 1.0. See survey/NOTICE.txt.
"""
from math import cos,sin
import numpy as np
import shapely as sh
from scipy.interpolate import CubicSpline
from geometry import mapxy
from south_frame import PLAN
from ring_frame import point,AX,EAST,WEST,GREEN,RED,TURN,LANE

C,S=cos(AX),sin(AX)
ROT=np.array([[C,-S],[S,C]])
BASE=np.array(point(0.,0.,0.)[:2])
PINS=np.array([mapxy(*PLAN[n]) for n in (44,45)])
GATE=(PINS-BASE)@ROT
Z=-.04173


def local(x,y):
    a=x-BASE[0]
    b=y-BASE[1]
    return C*a+S*b,C*b-S*a


def realign(s,p,A,N):
    """Splice the revised southern half-arc into the existing sampled road.

    Preserve the number of stations on each interval. This keeps the gym,
    branch indices, dashes and two registered gate junctions unchanged.
    """
    Q=(A-BASE)@ROT
    sel=np.flatnonzero((Q[:,0]>-354.)&(Q[:,0]<233.)&(Q[:,1]<55.))
    assert (np.diff(sel)==1).all()
    i,j=sel[0]-1,sel[-1]+1
    indices=[i,*[np.argmin(np.linalg.norm(A-pt,axis=1)) for pt in PINS],j]
    assert i<indices[1]<indices[2]<j
    data=np.vstack([Q[i],EAST[::-1],GATE,WEST[::-1],Q[j]])
    v=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(data,axis=0),axis=1))]
    normals=N[[i,j]]@ROT
    tangents=normals[:,::-1]*[1.,-1.]
    line=CubicSpline(v,data,bc_type=((1,tangents[0]),(1,tangents[1])))
    cuts=v[[0,len(EAST)+1,len(EAST)+2,-1]]
    u=np.r_[np.concatenate([np.linspace(a,b,k-h,endpoint=False)
                            for a,b,h,k in zip(cuts,cuts[1:],indices,indices[1:])]),v[-1]]
    q=line(u)
    grad=line(u,1)
    normal=grad[:,::-1]*[-1.,1.]/np.linalg.norm(grad,axis=1)[:,None]
    curv=np.abs(np.linalg.det(np.stack([grad,line(u,2)],axis=1)))/np.linalg.norm(grad,axis=1)**3
    assert curv.max()<.144 and np.linalg.norm(q[[0,-1]]-Q[[i,j]])<1.e-7
    new=A.copy()
    sides=N.copy()
    new[i:j+1]=q@ROT.T+BASE
    sides[i:j+1]=normal@ROT.T
    assert np.linalg.norm(new[indices[1:3]]-PINS)<1.e-7
    sub=sh.LineString(new[i:j+1])
    margin=sub.buffer(5.218,quad_segs=3)
    assert margin.is_valid and sub.is_simple
    s.avoid(p,list(margin.exterior.coords))
    s.meta['south_ring'].update(first=int(i),last=int(j),min_radius=round(float(1./curv.max()),3),
        worst_shift=round(float(np.linalg.norm(q-Q[i:j+1],axis=1).max()),3),
        joins=[list(map(float,pt)) for pt in GATE])
    return sh.LineString(new),np.r_[0.,np.cumsum(np.linalg.norm(np.diff(new,axis=0),axis=1))],new,sides


def crossings(A):
    q=(A-BASE)@ROT
    x=q[:,0]
    d=np.minimum.reduce([abs(x-LANE),abs(x-GREEN[0]),abs(x-TURN)])
    return (d<6.55)&(q[:,1]<-18.)


def light(x,y):
    a,b=local(x,y)
    return b<48. and -353.<a<229.


def junctions(s,net):
    """Branches and the raised path across each entry. Fillets are provisional."""
    p=s.part('09_roads','ring_branches','砚溪路南弯 · 支路与坡道入口',point(0.,0.,0.),AX)
    lane=next(g for name,g,*_ in net.routes if name=='west_loop')
    axis=sh.transform(lane,lambda a:(a-BASE)@ROT)
    station=[]
    for x,half,tip in [(LANE,3.313,72.084),(GREEN[0],3.171,GREEN[1]),(TURN,3.584,-10.084)]:
        y=axis.intersection(sh.LineString([(x,-74.),(x,-16.)])).y
        station.append((x,y))
        # Flaring the two sides of a T independently avoids a buried crossing
        # slab running underneath either of the sloped entrances.
        long=x!=GREEN[0]
        mouths=sh.box(x-half,y,x+half,tip)
        if long:
            left=x-half
            right=x+half
            r=6.039
            old=sh.box(left-9.12,y-3.22,right+9.12,y+3.18)
            wide=sh.union_all([old,mouths]).buffer(r).buffer(-r)
            mouths=wide.intersection(sh.box(left-8.706,y+2.206,right+8.706,tip-.002)).union(mouths)
        if x==TURN:
            front=sh.box(x-3.47,RED[1]-3.43,RED[0]+.051,RED[1]+3.443)
            mouths=mouths.union(front).buffer(5.811).buffer(-5.811)
        body=mouths.simplify(.036,preserve_topology=True)
        assert body.is_valid and body.geom_type=='Polygon'
        p.prism('asphalt',list(body.exterior.coords)[:-1],Z-.147,Z+.006)
        s.avoid(p,list(body.buffer(1.996).exterior.coords))
        if not long:
            for i in (-1,1):
                p.slab('step',x+i*(half-.04),y+5.487,x+i*(half+.541),tip,-.144,.034)
            p.slab('ochre',x-.077,y+3.093,x+.061,tip,-.082,Z+.013)
            continue
        for i in (-1,1):
            a=x+i*half
            # Path from the pavement along the two sides of the spur.
            tail=tip if i<0 or x==LANE else RED[1]-4.025
            p.slab('step',a,y+7.841,a+i*1.996,tail,-.153,.044)
            if x==TURN and i>0:
                p.slab('step',a,RED[1]+3.4,a+i*2.,tip,-.128,.041)
            p.slab('base',a,y+9.62,a+i*.177,tail,-.121,.053)
        # Raised crossing at each pedestrian axis plus a stripe of bars at
        # the vehicle mouth. The roadway below remains continuous.
        for j in range(10):
            u=x-half+.182+(j+.467)*(2*half-.364)/10
            p.box('line',u,y+6.474,Z+.019,.354,2.354,.012)
        centre=-13.288 if x==TURN else -9.174
        for i in (-1,1):
            a=centre+i*1.821
            b=centre+i*4.144
            p.inclined('walk',[(x-half,a),(x+half,a),(x+half,b),(x-half,b)],
                       (.038,.038,Z+.008,Z+.008),.139)
        p.slab('walk',x-half-.077,centre-1.831,x+half+.067,centre+1.831,-.104,.039)
        for j in range(9):
            u=x-half+.482+(2*half-.963)*j/8
            p.box('line',u,centre,.041,.426,2.587,.006)
        if x==LANE:
            for r in (28.387,66.798):
                p.slab('walk',x-half-3.,r,x+half+4.,r+3.998,-.151,.047)
                for i in (-1,1):
                    b=r+1.999+i*1.975
                    a=b+i*2.182
                    p.inclined('asphalt',[(x-half,b),(x+half,b),(x+half,a),(x-half,a)],
                               (.047,.047,Z+.008,Z+.008),.126)
            p.slab('walk',x-half-4.23,tip-.157,x+half+6.151,tip+4.24,-.197,.043)
            p.slab('asphalt',x-half,tip-1.814,x+half,tip,-.119,Z+.009)
        else:
            p.slab('walk',x-half-.096,centre+1.814,x+half+.115,-8.163,-.157,.042)
            p.prism('line',[(x+.112,-35.4),(x+.414,-35.4),(x+.414,-31.6),
                            (x+.945,-31.6),(x+.275,-29.578),(x-.367,-31.6),
                            (x+.112,-31.6)],Z+.009,Z+.021)
            p.slab('base',x-1.216,-25.019,x-1.039,-18.969,-.12,.047)
            for j in range(6):
                p.cylinder('steel',x-1.112,-24.72+.977*j,-.053,.751,.077,10)
                p.cylinder('pearl',x-1.112,-24.72+.977*j,.478,.664,.081,10)
    s.meta['south_ring']['branches']=station
    return p
