"""Two 15-riser flights visible in 2_r. The wooded exit is provisional."""
from functools import lru_cache
from math import cos,sin,radians
import numpy as np
import verge as v
import bend_site as bend

X,Y,Z=-275.866,-191.775,7.521
AZ=radians(50.011)
RISE=.13333
GO=(.34659,.36450)
WIDE=3.189
MID=2.69
NUM=15
A=GO[0]*NUM
B=A+MID
END=B+GO[1]*NUM
LOW=Z-2*RISE*NUM
HALF=Z-RISE*NUM
BASE=2.741
S,C=sin(AZ),cos(AZ)


def point(u,w=0.):
    return X+u*S+w*C,Y+u*C-w*S


def at(x,y):
    return ((x-X)*S+(y-Y)*C,(x-X)*C-(y-Y)*S)


FLIGHTS=[(*point(u),h,AZ,-RISE,[g]*NUM,WIDE*.5) for u,h,g in ((0.,Z,GO[0]),(B,HALF,GO[1]))]
# The upper approach runs between 4 bollards then turns left. The
# canopy hides the continuation beyond the lower tread. Connect it
# to the visible gap in 2-08_b and the south side of the road.
UPPER=[(*v.BARRIER,Z),(-280.178,-193.072,Z),(-278.51,-192.788,Z),
       (-277.281,-192.533,Z),(-276.552,-192.209,Z),(X,Y,Z)]
LOWER=[(*point(END),LOW),(*point(END+1.531),LOW),(-263.641,-180.257,3.507),
       (-263.015,-177.73,3.43),(-262.567,-174.864,3.326),
       (-261.609,-171.589,3.181),(-259.621,-169.031,3.046),
       (-257.018,-166.158,2.907),(-254.817,-163.51,2.812),
       (-253.341,-160.944,BASE),(-252.428,-158.87,BASE)]
DECKS={"turn":UPPER,"rest":[(*point(A),HALF),(*point(B),HALF)],"wood":LOWER}


@lru_cache(maxsize=3)
def strip(label):
    from scipy.interpolate import CubicSpline,PchipInterpolator
    pts=np.array(DECKS[label])
    t=np.r_[0,np.linalg.norm(np.diff(pts[:,:2],axis=0),axis=1).cumsum()]
    u=np.unique(np.r_[np.linspace(0.,t[-1],1+int(np.ceil(t[-1]/.289))),t])
    u=np.r_[u[:-1][np.diff(u)>.034],u[-1]]
    start=(.9819,.1894) if label=="turn" else (S,C)
    stop=(.419,.908) if label=="wood" else (S,C)
    spline=CubicSpline(t,pts[:,:2],bc_type=((1,start),(1,stop)))
    xyz=np.c_[spline(u),PchipInterpolator(t,pts[:,2])(u)]
    tangent=spline(u,1)
    right=tangent[:,[1,0]]*[1.,-1.]
    right/=np.linalg.norm(right,axis=1)[:,None]
    w=np.full(len(u),WIDE/2.)
    if label=="turn":w-=.0325*np.clip(1.-u/3.,0.,1.)
    return xyz,right*w[:,None]


@lru_cache(maxsize=1)
def panels():
    # Keep the corners and diagonals used in the mesh for a sloped
    # landing. A nearest-centreline lookup can reach across a nosing.
    polys=[]
    for k in DECKS:
        xyz,r=strip(k)
        col=np.stack([xyz-np.c_[r,np.zeros(len(xyz))],xyz+np.c_[r,np.zeros(len(xyz))]],axis=1)
        quad=np.concatenate([col[:-1],col[1:,::-1]],axis=1)
        polys.extend(quad[:,[0,1,2,0,2,3]].reshape(-1,3,3))
    polys=np.asarray(polys)
    o=polys[:,0]
    e=polys[:,1:]-o[:,None,:]
    if np.linalg.det(e[:,:,:2]).min()<=1.e-6:raise ValueError("Folded turn")
    return o,np.linalg.inv(e[:,:,:2]),e[:,:,2]


def height(x,y):
    if not (-283.8<x<-250. and -195.6<y<-157.):return None
    u,w=at(x,y)
    if abs(w)<WIDE/2+.003:
        for start,g,z in ((0.,GO[0],Z),(B,GO[1],HALF)):
            if start-.0001<=u<=start+g*NUM:
                return z-RISE*min(NUM,1+int(max(0.,u-start)/g))
    o,inv,h=panels()
    d=np.einsum('ni,nij->nj',[x,y]-o[:,:2],inv)
    ids=np.flatnonzero((np.min(d,axis=1)>-1.e-5)&(np.sum(d,axis=1)<1.00001))
    if len(ids):
        j=ids[0]
        return float(o[j,2]+np.dot(d[j],h[j]))
    return None


def guide():
    return dict(steps=FLIGHTS,decks=[[np.c_[pts,w].round(6).tolist(),name]
              for name in DECKS for pts,w in [strip(name)]])


def walks():
    use=[p[:2] for k in (UPPER,LOWER) for p in k]
    track=[(-290.735,-194.965),(-287.791,-194.387),(-284.332,-193.799)]
    track+=use[:len(UPPER)]+[point(u) for u in (1.08,3.,5.1,7.,8.1,10.37,12.46)]
    track+=use[len(UPPER):]+bend.EXIT[1:]+bend.ELBOW
    return [("HillsideWood","百年亭北径 · 过桩下阶至育英路（下口推定）",1.117,track),
            ("HillsideRise","百年亭北径 · 从林下回登",1.041,track[-2::-1])]


def grade(s,level):
    x,y=s.xx,s.yy
    def smooth(t):
        q=np.clip(t,0.,1.)
        return q*q*(3.-2.*q)
    # Allow for both the stair-tooth profile and 4 m DEM interpolation.
    # Keep the lower land close to the walk, below the paving.
    level(-264.68,-250.,-183.,-163.,
          np.interp(y,[-184.,-178.,-168.,-161.],[3.09,3.15,2.702,BASE-.223]),9.21)
    level(-256.35,-248.,-163.,-154.,BASE-.097,5.)
    take=(x>-295.)&(x<-247.)&(y>-210.)&(y<-162.)
    u,w=at(x[take],y[take])
    a=smooth((u+13.)/6.)*smooth((END+8.1-u)/5.2)*smooth((14.-abs(w))/6.)
    # Slide the northern verge down to meet the lower commercial lane.
    a*=smooth((x[take]+292.7)/7.)*smooth((-y[take]-168.3)/8.)
    z=np.interp(u,[-7.,-4.1,-1.8,A-1.22,A+.4,B-1.14,END-1.,END+2.5],
                [Z-.072,Z-.072,Z-.372,HALF-.067,HALF-.303,HALF-.311,LOW-.284,LOW-.389])
    s.zz[take]+=a*(z-s.zz[take])

    # Nearly level top approach at the posts.
    level(-284.16,-279.93,-195.84,-191.341,Z-.072,2.861)
    trim(s)


def grade_samples():
    for j,key in enumerate(DECKS):
        xyz,right=strip(key)
        for p,v in zip(xyz,right):
            for d in np.linspace(-1.,1.,17):
                yield p[0]+d*v[0],p[1]+d*v[1],p[2]
    for x,y,z,a,d,go,w in FLIGHTS:
        for n,depth in enumerate(go):
            for u in np.linspace(n*depth,(n+1)*depth,5):
                for v in np.linspace(-w,w,11):
                    yield x+S*u+C*v,y+C*u-S*v,z+(n+1)*d


def trim(s):
    # In particular the southwest-to-northeast diagonal of the 4 m
    # (8 m in preview) terrain can pass right through the last tread.
    # Lower the four supporting nodes wherever an upper surface
    # could be exposed. Then add the finer shoulder on this cut.
    x,y,z=map(np.array,zip(*grade_samples()))
    a=(x-s.X[0])/s.step
    b=(y-s.Y[0])/s.step
    i,j=np.floor(a).astype(int),np.floor(b).astype(int)
    u,v=a-i,b-j
    weights=np.c_[1.-np.maximum(u,v),np.maximum(0.,u-v),np.maximum(0.,v-u),np.minimum(u,v)]
    cells=(j*len(s.X)+i)[:,None]+[0,1,len(s.X),len(s.X)+1]
    earth=s.zz.ravel()
    cut=np.sum(earth[cells]*weights,axis=1)-z+.067
    diff=np.zeros_like(earth)
    np.maximum.at(diff,cells,cut[:,None])
    s.zz-=diff.reshape(s.zz.shape)


def apron():
    """Leave a break in the south kerb of the arterial road."""
    from shapely.geometry import LineString
    return LineString([*bend.EXIT,*bend.ELBOW]).buffer(WIDE*.5+.282)
