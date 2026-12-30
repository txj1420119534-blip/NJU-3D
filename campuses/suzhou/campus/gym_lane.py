"""砚溪路 near #30. Short realignment of OSM w1596831415.

© OpenStreetMap contributors, ODbL 1.0. See survey/NOTICE.txt. G05 and
G06 constrain the western mouth, southwest kerbs and lane markings.
All lateral distances are grid metres, angles in radians.
"""
from math import atan,cos,sin,hypot,pi
import numpy as np
import shapely as sh
from scipy.interpolate import CubicSpline

from geometry import GRID,rotate,lerp
from gym_frame import point,ORIGIN
from terrain import fill

Y=[-106.,-85.,-72.,-63.,-51.,-36.,-16.,0.,15.,32.,58.,81.]
X=[-66.297309,-66.580266,-66.326038,-66.529997,-67.429443,-70.601306,
   -72.726889,-71.863801,-69.967056,-66.587825,-62.363245,-61.435965]
AXIS=CubicSpline(Y,X,bc_type='natural')
WEST=-1.2427918
ENTRY=3.5500467
ENDS={1:13.529134,-1:-13.5530114}
HALF=3.55
Z=-.04173
KERB=.04127
PAVE=.032
LOC=np.array(point(0.,0.,0.)[:2])
ROT=np.array([[cos(GRID),-sin(GRID)],[sin(GRID),cos(GRID)]])


def site(x,y):
    return rotate(x-LOC[0],y-LOC[1],-GRID)


def cross(y,d=0.):
    a=atan(float(AXIS(y,1)))
    return float(AXIS(y))+d*cos(a),y-d*sin(a)


def mouth(sign,offset=0.):
    """An exact fillet from the west approach, tangent to the bent kerb."""
    y=ENDS[sign]
    k=float(AXIS(y,1))
    c=1./hypot(k,1.)
    r=(y-WEST-sign*ENTRY+HALF*c*k)/(sign-c*k)
    x=float(AXIS(y))-(HALF+r)*c
    v=WEST+sign*(ENTRY+r)
    return [(-98.12,WEST+sign*(ENTRY+offset))]+[
        (x+(r-offset)*cos(t),v+(r-offset)*sin(t))
        for t in np.linspace(-pi*.5*sign,-atan(k),65)]


def realign(path,d,A,N):
    """Preserve all other vertices, the original sampler and its seed."""
    q=(A-LOC)@ROT
    sel=np.flatnonzero((q[:,0]>-90)&(q[:,0]<-45)&(q[:,1]>-124)&(q[:,1]<105))
    assert (np.diff(sel)==1).all()
    i,j=sel[0]-1,sel[-1]+1
    lo,hi=q[i,1],q[j,1]
    assert lo<Y[0] and hi>Y[-1]
    slopes=(-N[[i,j]]@ROT)
    grad=-slopes[:,1]/slopes[:,0]
    # Cubic terminations with the actual former tangent at both joins.
    low=CubicSpline([lo,Y[0]],[q[i,0],X[0]],bc_type=((1,grad[0]),(1,AXIS(Y[0],1))))
    high=CubicSpline([Y[-1],hi],[X[-1],q[j,0]],bc_type=((1,AXIS(Y[-1],1)),(1,grad[1])))
    nodes=sorted(set([*Y,*ENDS.values(),lo,hi,-94.,-84.,-73.,-58.,-33.,-20.,
                      -11.3,11.3,20.,33.,42.,65.,96.]))
    yy=np.r_[np.concatenate([np.linspace(a,b,int(np.ceil((b-a)/.59)),endpoint=False)
                             for a,b in zip(nodes,nodes[1:])]),hi]
    def value(n):
        return np.where(yy<Y[0],low(yy,n),np.where(yy>Y[-1],high(yy,n),AXIS(yy,n)))
    v=np.c_[value(0),yy]@ROT.T+LOC
    tangent=value(1)
    normal=(np.c_[-np.ones_like(yy),tangent]/np.hypot(1.,tangent)[:,None])@ROT.T
    assert np.linalg.norm(v[[0,-1]]-A[[i,j]])<1e-6
    B=np.vstack([A[:i],v,A[j+1:]])
    normals=np.vstack([N[:i],normal,N[j+1:]])
    dist=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(B,axis=0),axis=1))]
    return sh.LineString(B),dist,B,normals,(i,i+len(v)-1,j-i+1-len(v))


def lip(y,sign):
    # Taper both road shoulders into the two apron crossings.
    a=abs(y)-12.6
    if sign<0:a=min(a,abs(y+69.5)-12.2,abs(y-76.)-3.78)
    else:a=min(a,abs(y+77.)-4.2,abs(y-76.)-4.2)
    return Z+.009+.074*min(max(a/1.94,0.),1.)


def outline(p,road,back,z=KERB):
    for a,b,c,d in zip(road,road[1:],back[1:],back):
        p.inclined('step',[a,b,c,d],[z]*4,.19)
        p.wall('base',a,b,Z-.036,z,.038)
        p.beam('joint',(*a,z+.002),(*d,z+.002),.012,.005)


def lay(net,centers,left,right,side,span):
    """One mesh for the local road. The first/last edges use exact seams."""
    s=net.s
    p=s.site('09_roads','gym_lane','砚溪路 | 体育馆弯道',*ORIGIN)
    i,j,_=span
    if 'side_entries' in s.meta:
        # The first few stations south of the fitted corridor now belong to
        # the west island and its transition. Preserve all photo controls.
        Yc=((centers[i:j+1,:2]-LOC)@ROT)[:,1]
        i+=int(np.searchsorted(Yc,-108.74))
    def local(X):
        v=X[i:j+1]
        assert np.abs(v[:,2]-Z).max()<1.e-6
        return (v[:,:2]-LOC)@ROT
    west,middle,east=map(local,(left,centers,right))
    outer,inside=map(local,(side[1],side[-1]))
    y=middle[:,1]
    lo,hi=[int(np.argmin(abs(y-ENDS[sign]))) for sign in (-1,1)]
    for sign,k in ((-1,lo),(1,hi)):
        assert np.linalg.norm(mouth(sign)[-1]-west[k])<.00001
        assert np.linalg.norm(mouth(sign,1.57)[-1]-outer[k])<.00001
    def edge(a,b,z,h):
        p.poly('base',[(*a,z),(*a,Z-.114),(*b,Z-.114),(*b,h)])
    for k in range(len(y)-1):
        for sign,strip,walk in ((1,west,outer),(-1,east,inside)):
            a,b=strip[k:k+2]
            c,d=middle[k:k+2]
            r,t=walk[k:k+2]
            polygon=[(*c,Z),(*d,Z),(*b,Z),(*a,Z)]
            p.poly('asphalt',polygon if sign==1 else polygon[::-1])
            if sign==1 and lo<=k<hi:continue
            z,h=lip(y[k],sign),lip(y[k+1],sign)
            edge(a,b,z,h)
            edge(r,t,KERB,KERB)
            u=lerp(a,r,.174);v=lerp(b,t,.174)
            p.inclined('step',[a,b,v,u],[z,h,h,z],.06)
            p.inclined('walk',[u,v,t,r],[z,h,KERB,KERB],.06)
            if k%2==1:
                p.beam('base',(*u,z+.002),(*r,KERB+.002),.017,.004)
            x,w=lerp(a,c,.027),lerp(b,d,.027)
            p.beam('line',(*x,Z+.004),(*w,Z+.004),.094,.005)
    # Dashed centre line, derived from paired ends rather than road samples.
    route=sh.LineString(middle)
    base=route.project(sh.Point(cross(-77.781)))
    for t in np.arange(base-4*np.floor(base/4),route.length,4.):
        y0=route.interpolate(t).y
        if -14.<y0<16. or t+2>route.length:continue
        c,d=[route.interpolate(t+v).coords[0] for v in (0.,1.991)]
        p.beam('line',(*c,Z+.004),(*d,Z+.004),.137,.006)
    a,b=mouth(-1),mouth(1)
    apron=sh.Polygon(a+west[lo+1:hi].tolist()+b[::-1])
    assert apron.is_valid
    fill(p,'asphalt',apron,Z)
    for sign,q in [(-1,a),(1,b)]:
        outline(p,q,mouth(sign,1.57))
        for u,v in zip(q,q[1:]):
            if np.linalg.norm(np.subtract(v,u))>.02:
                p.beam('line',(*u,Z+.007),(*v,Z+.007),.074,.007)
    # Short taper into the off-street planted strips west of the mouth.
    apron_info=dict(osm=1596831415,source='G05 G06 M1 M2',range_y=[float(y[0]),float(y[-1])],
                    mouth_length_m=[round(sh.LineString(q).length,3) for q in (a,b)],
                    centre=middle.tolist())
    s.meta['gym_lane']=apron_info
    return set(range(i,j))
