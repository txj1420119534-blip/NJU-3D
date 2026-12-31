"""Rear doorway, high apron and approach of the former seventh canteen.

T follows the actual skew of the long wall, starting at its eastern toe.
D is outward, into the yard. U west, V north as in seven.py.
"""
from math import sin,cos
import numpy as np
import shapely as sh
import verge
import seven_yard as y
import seven as b
import seven_back as r

C=cos(r.SKEW)
S=sin(r.SKEW)
START=(float(b.SETBACK[0]),float(b.SETBACK[2]))
END=(26.623,68.871)
# Nominal projection of the wall. The near glass is 110 mm behind this
# face. Set to zero to evaluate the simpler straight wall alternative.
BAY=.627
PAIR=(1.50909,2.1454,1.62626,9.15323,11.73256)
RETURN=(7.179,9.361)
VENT=(7.79,8.487,9.181,11.556)
DOOR=(9.487,11.363,10.812)
COVERED=((14.198,15.817),(16.459,18.024),(18.644,20.269),
         (20.872,22.493),(25.144,26.794))


def uv(t,d=0.):
    return START[0]+C*t-S*d,START[1]+S*t+C*d


def world(t,d=0.):
    return b.world(*uv(t,d))


def local(u,v):
    x,y=u-START[0],v-START[1]
    return C*x+S*y,C*y-S*x

# Coordinates picked on view 30 (2-17, down). The joints are also
# visible in 31 (3-13, down). The curved end disappears under foliage.
JOINTS=((584,226),(665,227),(586,295),(664,295),(579,397),(662,383),
        (575,441),(667,424),(621,483),(581,506),(557,641),(350,472),
        (421,454),(386,577),(454,552),(499,654),(432,697),(145,566),(139,475))
SOUTH=(b.EAST[0],b.SETBACK[1])
# Work within the established profile of the main bend. Intersect rather
# than drawing a second road underneath the trees.
OUTLINE=(SOUTH,(START[0],b.SETBACK[1]),START,END,y.APRON[-1],
         *[uv(*p) for p in (
          (36.396,17.163),(33.382,14.046),(28.376,10.656),(25.392,10.019),
          (22.535,9.641),(15.236,9.291),(7.779,9.854),(5.402,9.978),
          (4.289,10.089),(4.275,13.673),(4.449,14.79),(4.876,16.522),
          (5.56,18.31),(6.532,20.281),(8.291,23.085),(10.3,26.7),
          (-2.1,23.9),(-10.175,20.78),(-12.226,16.682),(-7.521,16.392),(-3.216,16.137),
          (-2.912,15.78),(-3.134,13.343),(-3.235,10.146),(-5.421,9.839),
          (-7.882,8.63),(-8.517,7.821),(-8.781,3.759))])
CUT=2.931
ROUTE=("SevenBend","SevenEast")


def edge():
    # A separate TIN meets the straight 23 m edge of the north slab.
    # Give it a 1.2 mm overlap so float32 vertices of its many short
    # edges cannot leave slits. Sink the lip 0.75 mm under the slab.
    uv=list(OUTLINE)
    for i in (3,4):uv[i]=(uv[i][0]+.0012,uv[i][1])
    return y.shape(uv).difference(verge.axis().buffer(CUT))


def lip():
    return edge().buffer(.154)


def road(u):
    return np.interp(u,[-25.,-21.,-16.,-11.,-6.,-.6,7.,17.,26.],
                     [6.634,6.541,6.516,6.622,6.787,6.946,7.174,7.26,7.382])


def fall(distance):
    # The dots at the start of the pale strip are nearly level in
    # the two photographs. Model the fall towards the trees as a ramp.
    t=np.clip((distance-3.832)/9.735,0.,1.)
    return t*.737+.263*t*t*(3.-2.*t)


def grade(s):
    sel=(s.xx>=-462.)&(s.xx<=-403.)&(s.yy>=-131.)&(s.yy<=-73.)
    x,n,z=s.xx[sel],s.yy[sel],s.zz[sel]
    u,v=b.uv(x,n)
    t,d=local(u,v)
    dist=sh.distance(verge.axis(),sh.points(x,n))
    # Interpolate between the known ends of the road. Leave the
    # bath-side junction and the building's lower hall untouched.
    a=y.ease(x,-405.,-412.)*y.ease(u,14.,6.)*y.ease(dist,9.87,4.382)
    z+=a*(road(u)-z)
    # Raise the bank backing the retaining wall. Keep the supporting
    # terrain *below* the court and below the kitchen's ground floor.
    side=y.ease(d,2.13,7.303)*y.ease(t,-15.,-9.)*y.ease(u,29.43,23.32)
    side*=y.ease(dist,2.782,6.362)*y.ease(d,24.,19.62)
    crest=y.yard(u)-.137
    ramp=road(u)+fall(dist)*(crest-road(u))
    z+=side*(ramp-z)
    s.zz[sel]=z
    # A 4 m vertex outside the kitchen still influences its interior.
    # Each grid node supports the six adjoining triangles. Keep every
    # vertex contributing to that floor below it, even at a coarse LOD.
    limit=(s.xx>=-491.)&(s.xx<=-401.)&(s.yy>=-151.)&(s.yy<=-82.)
    x,n=s.xx[limit],s.yy[limit]
    poly=y.shape([(SOUTH[0],45.015),*OUTLINE[:4],y.APRON[1],(y.APRON[1][0],45.015)])
    corners=np.stack([x,n],axis=-1)[:,None,:]+s.step*np.array(
        [(-1.,-1.),(.0,-1.),(1.,.0),(1.,1.),(.0,1.),(-1.,.0)])
    protect=sh.intersects(poly,sh.polygons(corners))
    s.zz[limit]=np.where(protect,np.minimum(s.zz[limit],4.266),s.zz[limit])


def level(xy,terrain):
    u,v=b.uv(*xy.T)
    dist=sh.distance(verge.axis(),sh.points(*xy.T))
    low=terrain+verge.HEIGHT+.0028
    target=road(u)+verge.HEIGHT
    tie=y.ease(dist,3.762,5.947)
    high=y.yard(u)
    bottom=low+tie*(target-low)
    t,d=local(u,v)
    slope=(1.-fall(dist))*y.ease(t,14.62,7.36)
    return high+slope*(bottom-high)-.00075*y.ease(u,26.585,26.623)


def prepare(data):
    """Prepare the same indexed faces used by the free walk in the viewer."""
    if not data:return None
    rows=np.asarray(data["points"])[np.asarray(data["index"])]
    a=rows[:,0].T
    b0=rows[:,1].T-a
    b1=rows[:,2].T-a
    det=b0[0]*b1[1]-b0[1]*b1[0]
    if not (det>1.e-8).all():raise ValueError("Upside-down court")
    return a,b0,b1,det


def height(surface,x,n,ground):
    a,b0,b1,det=surface
    u,v=x-a[0],n-a[1]
    m=(u*b1[1]-v*b1[0])/det
    t=(b0[0]*v-b0[1]*u)/det
    k=np.flatnonzero((m>=-1.e-6)&(t>=-1.e-6)&(m+t<=1.000001))
    if k.size:
        i=k[0]
        return a[2,i]+b0[2,i]*m[i]+b1[2,i]*t[i]
    u,v=b.uv(x,n)
    if u>26.622 and v>68.871:return y.DRIVE_Z
    return ground+verge.HEIGHT


DOCK=(12.718,4.623)


def walks():
    bend=[(9.512,24.442),(7.631,24.015),(6.384,23.537),(5.29,22.811),
          (4.125,21.479),(2.909,19.939),(1.69,18.047),(.968,16.225),
          (.613,14.137),(.642,11.915),(1.103,9.947),(2.394,8.13),
          (4.038,6.85),(6.493,5.507),(8.591,4.812),(10.664,4.558),DOCK]
    east=[DOCK,(15.166,4.465),(18.412,4.309),(21.777,4.436),
          (24.846,5.226),(27.978,6.655),(30.196,8.619),(32.139,10.683),
          (34.472,12.962),(36.179,14.74),(37.522,15.816),(38.653,16.627)]
    return [(ROUTE[0],"原七食堂 · 沿林下弯道至后场",1.184,[world(*p) for p in bend]),
            (ROUTE[1],"原七食堂 · 折墙外至北巷",1.241,
             [world(*p) for p in east]+[b.world(27.308,88.837)])]


def gaze(key,x,n,z,a,b1,h,blend):
    t,d=local(*b.uv(x,n))
    if key==ROUTE[0]:
        k=blend(d,15.299,9.58)*.685*blend(t,12.824,9.921)
        target=(*world(5.376+.311*t,.314),9.747)
    else:
        k=blend(t,20.26,26.779)*.517*blend(t,36.83,29.656)
        target=(*b.world(27.61,76.94+.693*(t-27.)),10.915)
    return a+k*(target[0]-a),b1+k*(target[1]-b1),h+k*(target[2]-h)

# One (left endpoint, right endpoint, number of intervals to next pair)
# per visible station. Some boards are under trees. The inner pale run
# crosses the broad dark strips; the small transverse patch has thin seams.
TILES=(
 ((2.31,10.147,4.209,10.058,4),(2.434,11.78,4.262,11.668,5),
  (2.322,14.321,4.27,13.84,2),(2.243,15.435,4.407,14.857,3),
  (2.4,17.077,4.903,16.224,4),(3.517,19.382,5.703,18.671,5),
  (5.344,22.109,7.192,21.491,0)),
 ((-3.235,10.178,-1.362,10.221,7),(-3.119,13.552,-1.41,13.436,6),
  (-3.106,16.659,-1.402,16.035,6),(-2.242,19.285,-.614,18.496,6),
  (-1.07,22.17,.501,20.974,3),(-.14,23.287,1.292,22.471,0)),
 ((-6.753,7.693,-6.672,9.686,8),(-1.362,8.036,-1.362,10.221,6),
  (2.299,8.123,2.31,10.147,3),(4.246,8.278,4.209,10.058,5),
  (7.683,8.55,7.691,9.793,0)))


def courses(group):
    for start,stop in zip(group,group[1:]):
        n=start[4]
        rows=np.linspace(start[:4],stop[:4],n+1).reshape(-1,2,2)
        for a,d in zip(rows,rows[1:]):
            yield sh.Polygon([world(*xy) for xy in [a[0],a[1],d[1],d[0]]])

# Foliage follows the openings between crowns in 2-17, 3-12 and 3-13.
# Tree coordinates are inferred. Trunks are mostly hidden in those views.
SHADE=((-20.0,11.0,1.375),(-20.4,5.438,1.314),(-15.85,9.42,1.43),
       (-15.122,4.028,1.658),(-10.74,9.83,1.32),(-11.91,4.59,1.304),
       (-11.61,13.747,1.266),(-7.82,13.36,1.18),(-4.61,11.427,1.067),
       (5.813,11.836,0.953),(6.49,15.813,1.143),(9.62,19.868,1.353),
       (9.91,11.823,1.27),(14.42,12.91,1.362),(18.74,11.85,1.485),
       (22.512,11.395,1.253),(26.617,12.491,1.319),(30.64,14.315,1.245),
       (34.624,17.93,1.153),(38.857,20.846,1.237),(42.294,22.065,1.116),
       (14.93,20.676,1.323),(19.73,20.95,1.363),(24.876,20.766,1.478),
       (29.498,18.937,1.156),(32.952,21.388,1.171),(20.297,16.899,0.966),
       (11.247,15.84,1.13),(26.519,16.731,1.211),(-17.236,-0.29,1.447),
       (-22.928,2.534,1.212),(-12.928,0.3,1.112),(-15.937,-3.604,1.29),
       (-18.883,-5.51,1.237))
