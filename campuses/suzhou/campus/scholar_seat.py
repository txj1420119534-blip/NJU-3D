"""Joint circular seat and the local grade inside the three grove paths.

The first six joints and the west end are recoverable in V265 and G07.
The last return is inferred in a partly concealed area. Keep the road
surface, its original survey controls and the lower pond unchanged.
"""
from functools import lru_cache
import numpy as np
import shapely as sh
from geometry import SCALE,mapxy
from terrain import chaikin,pts

# The visible seam centre at ZF is on the front plane, facing the lawn.
U0,V0,A0,K,L,ZF=779.29577741,803.91343839,1.16016711,-.04246271,4.30272372,8.10139553
LAST=9.206
LEVEL=ZF-.229
INLAY=(1.21984,1.70989)


def at(t,offset=0.):
    a=A0+K*L*np.asarray(t)
    u=U0+((np.sin(a)-np.sin(A0))/K-offset*np.sin(a))/SCALE
    v=V0+((np.cos(a)-np.cos(A0))/K-offset*np.cos(a))/SCALE
    return u,v


def axis(t,offset=0.):
    return mapxy(*at(t,offset))


def edge():
    return np.column_stack(axis(np.linspace(0.,LAST,129)))


@lru_cache(maxsize=1)
def outline():
    from scholar_frame import UP,OVER,CENTRE
    q=UP+[(789.679,785.359),(793.564,782.832)]+OVER+CENTRE[-2:0:-1]
    inner=sh.Polygon(chaikin(pts(q),3,True)).buffer(-1.72,quad_segs=3)
    sh.prepare(inner)
    return inner


@lru_cache(maxsize=1)
def field():
    zone=outline()
    line=sh.Polygon(np.vstack([edge(),pts([(805.083,800.79),(796.292,809.33),
                                         (783.171,810.154)])])).buffer(1.049)
    assert line.is_valid and zone.contains(line)
    return zone.boundary,line


def height(x,y):
    """Smooth fall from the old grade to the level foot of the white arc."""
    from scholar_frame import floor
    edge,stage=field()
    p=sh.points(x,y)
    outside=sh.distance(edge,p)
    inside=sh.distance(stage,p)
    t=inside/(inside+outside)
    t=.88*t+.12*t*t*(3.-2.*t)
    return LEVEL+(floor(x,y)-.136-LEVEL)*t


def patch(s,t):
    """A real cut with the same 5 m terrain edge height. No duplicate turf."""
    from scholar_frame import lawn
    area=outline()
    assert lawn().contains(area) and area.disjoint(t.scholar_pond)
    t.scholar_cut=sh.union(area,t.scholar_pond)
    sh.prepare(t.scholar_cut)
    t.scholar_patch=area
    t.scholar_limits=area.bounds
    # Clip triangle edges to the margin. Share all vertices of the patch,
    # including the clipped cells and the joins at the lawn boundary.
    a,b,x,y=area.bounds
    dx=.404
    X,Y=np.meshgrid(np.arange(a,x,dx),np.arange(b,y,dx))
    cells=sh.box(X.ravel(),Y.ravel(),(X+dx).ravel(),(Y+dx).ravel())
    sections=sh.intersection(cells,area)
    triangles=sh.orient_polygons(sh.get_parts(sh.constrained_delaunay_triangles(sections)))
    triangles=triangles[sh.area(triangles)>1.e-8]
    xyz=sh.get_coordinates(triangles).reshape(-1,4,2)[:,:3]
    xy,idx=np.unique(xyz.reshape(-1,2).round(7),axis=0,return_inverse=True)
    heights=height(*xy.T)
    mat=s.part('08_land','scholar_lawn','院士林 | 弧凳、草坪与坡脚的接坡',tags=(51,))
    mat.index(mat.verts(np.c_[xy,heights]),idx.reshape(-1,3),'moss')
    s.meta['grove_field']=dict(level=LEVEL,surface=area.area,vertices=len(xy),
                               start=[U0,V0],azimuth=A0,curvature=K,length=L*LAST,seam=L)


def seats(s):
    """Stone plinth, fascia, cap and small open joints between panels."""
    m=s.part('10_places','scholar_bench','院士林 | 白色弧凳与凹缝',tags=(51,))
    def v(t,w,h):return (*axis(t,w),LEVEL+h)
    def stripe(key,i,j,u,vv,b,h,n):
        points=[]
        for t in np.linspace(i,j,n+1):
            points.extend([v(t,u,b),v(t,vv,b),v(t,vv,h),v(t,u,h)])
        f=[(0,3,2,1),(n*4,n*4+1,n*4+2,n*4+3)]
        for k in range(n):
            for a in range(4):
                b0=a+4*k
                c=(a+1)%4+4*k
                f.append((b0,c,c+4,b0+4))
        m.index(m.verts(points),f,key)
    stripe('grey_tile',0.,LAST,.072,.571,-.233,.213,159)
    for i in range(10):
        a,b=i+.007,min(i+1.,LAST)-.007
        n=18 if i!=9 else 4
        stripe('ivory',a,b,0.,.635,.059,.391,n)
        stripe('cloud',a-.0014,b+.0014,-.031,.668,.387,.463,n)
        if i:
            stripe('slate',i-.008,i+.008,.059,.616,.038,.404,1)
    # The image supports four dark blocks, not legible characters.
    left,right=INLAY
    for a in np.linspace(left,right,4,endpoint=False):
        stripe('mulberry',a,a+(right-left)/4.-.006,-.046,.013,.073,.386,3)
    path=sh.LineString(edge())
    s.meta['south_hill']['scholar']['seat']=path.length
    return path
