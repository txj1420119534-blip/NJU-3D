"""The road rising from Kongzi Road to the commercial court and centennial hill.

Distances grow towards Kongzi Road, from the first measured yellow dash
near 2-09. Positive lateral offsets are to the hillside (local left).
"""
from functools import lru_cache
import numpy as np
from shapely.geometry import LineString,Point
from scipy.interpolate import CubicSpline

# 2_d and 2-04_d. The first and last portions are less constrained.
AHEAD=[(-489.,-53.),(-397.,-112.),(-378.3,-139.97),(-367.13,-157.706),
       (-357.3,-171.301),(-350.52,-180.181)]
ORIGIN=(-346.28,-185.327)
CENTRE=[ORIGIN,(-341.41,-190.811),(-338.91,-193.685),(-335.167,-198.146),
        (-330.61,-204.213),(-325.386,-211.409),(-321.675,-217.343),
        (-316.971,-222.319),(-311.271,-228.135),(-304.332,-237.09),
        (-299.167,-245.12),(-291.49,-257.01),(-282.52,-276.68),
        (-276.94,-296.23),(-273.495,-318.81)]
HILL=[(-330.487,-203.182),(-325.063,-202.147),(-320.021,-201.059),
      (-313.719,-199.816),(-303.144,-197.174),(-291.363,-195.023),
      (-282.063,-193.37),(-281.913,-193.341)]
OLD_ROAD=[(-650.,-194.),(-593.,-194.),(-535.,-194.),(-491.,-195.),(-417.7,-195.35),
          (-379.,-195.56),(-365.494,-194.873),(-355.934,-194.946),(-351.485,-195.332),
          (-342.673,-194.801),(-339.13,-193.91)]
JUNCTION=[(-351.92,-192.226),(-349.92,-191.906),(-347.182,-190.163),
          (-345.822,-190.148),(-342.992,-193.655),(-342.691,-199.073),(-353.972,-198.238)]
SOUTH=[(-332.097,-198.854),(-328.91,-199.247),(-325.842,-200.263),
       (-324.625,-203.901),(-322.61,-204.579),(-323.558,-207.263),
       (-323.13,-209.512),(-322.52,-211.998),(-327.763,-208.62)]
# Contour of the carriageways at the hill path junction, including the
# two rounded corners. The hedge follows this instead of an arbitrary arc.
RIM=[(-332.811,-195.68),(-331.242,-197.287),(-328.91,-199.247),(-325.842,-200.263),
     (-323.517,-200.177),(-317.959,-199.191),(-312.28,-197.99)]
TOE=[(-309.126,-199.112),(-311.082,-200.015),(-314.816,-201.416),
     (-319.631,-202.613),(-322.272,-203.806),(-322.883,-205.013),
     (-323.63,-207.494),(-323.359,-209.508),(-322.492,-211.979)]
SPACING=5.672
DASH=1.886
LAMP=(-333.965,-205.618)
COVER=(-329.255,-200.372)
LITTER=(-328.858,-199.203)
SPEED=(-353.574,-195.199)
BARRIER=(-282.063,-193.37)
NO_CARS=(-283.864,-196.021)


def spline(coords,ds=.691):
    a=np.asarray(coords,dtype=float)
    u=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))]
    seg=CubicSpline(u,a,bc_type="natural")
    t=np.unique(np.r_[u,np.linspace(0.,u[-1],int(np.ceil(u[-1]/ds))+1)])
    return LineString(seg(t)).simplify(.008)


# Leave the 2-10 notice board and the lane junction where they were
# surveyed. On the other side of the bend, the last pavers in 2-17
# reach the centre of the old road. A short deviation reconciles the
# two local registrations under foliage. Shape and magnitude estimated.
BEND=(75.116,90.566,3.526)


def local_bend(line,params=BEND):
    from shapely.ops import substring
    start,peak,offset=params
    stop=line.project(Point(-403.521,-114.738))
    first=substring(line,0.,start)
    last=substring(line,stop,line.length)
    p=np.asarray(substring(line,start,stop).segmentize(.341).coords)
    t=start+np.r_[.0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    w=np.where(t>peak,(stop-t)/(stop-peak),(t-start)/(peak-start))
    delta=offset*np.sin(w*np.pi*.5)**2
    middle=LineString(p+delta[:,None]*np.array([.719,.695])).simplify(.004)
    return LineString([*first.coords,*list(middle.coords)[1:-1],*last.coords])


@lru_cache(maxsize=4)
def axis(legacy=False,*,court=True):
    from shapely.ops import substring
    # Keep the previously checked centennial bend downstream of -17 m.
    base=spline(AHEAD+CENTRE,.325)
    station=base.project(Point(ORIGIN))-17.164
    tail=substring(base,station,base.length)
    incoming=spline([(-489.,-53.),(-430.98,-88.018),(-406.691,-105.159),
            (-400.,-113.),(-391.109,-130.32),(-385.872,-138.21),
            (-379.582,-145.74),(-376.006,-150.431),(-367.865,-160.809),
            (-360.95,-167.041),tail.coords[0]],.325)
    full=LineString([*incoming.coords,*list(tail.coords)[1:]])
    if legacy:return full
    # Between the end of the tree belt and the Yuying junction the
    # notice case on 2-10_b locates the north-east curb. Match the
    # existing downstream road exactly at the beginning of the turn.
    begin=full.project(Point(-430.98,-88.018))
    end=full.project(Point(-391.109,-130.32))
    start=substring(full,0.,begin)
    rest=substring(full,end,full.length)
    edit=spline([start.coords[-1],(-423.317,-94.147),(-414.276,-103.255),
                 (-403.521,-114.738),(-401.041,-117.179),(-394.836,-123.285),
                 (-392.998,-126.049),rest.coords[0]],.284)
    # Keep the junction station even if the simplifier drops it on
    # the nearly straight run. Snap the path, never the ground survey.
    pts=list(edit.coords)
    close=Point(-403.521,-114.738)
    i=min(range(len(pts)),key=lambda i:close.distance(Point(pts[i])))
    if close.distance(Point(pts[i]))<.041:
        pts[i]=tuple(close.coords[0])
    else:
        j=edit.project(close)
        pts.insert(next(i for i,q in enumerate(pts) if edit.project(Point(q))>j),tuple(close.coords[0]))
    line=LineString([*start.coords,*pts[1:-1],*rest.coords])
    return local_bend(line) if court else line


@lru_cache(maxsize=1)
def offset():
    return axis().project(Point(ORIGIN))


def frame(s):
    q=axis()
    t=np.clip(s+offset(),0.,q.length)
    a=np.array(q.interpolate(max(t-.091,0.)).coords[0])
    b=np.array(q.interpolate(t+.091).coords[0])
    forward=(b-a)/np.linalg.norm(b-a)
    return np.array(q.interpolate(t).coords[0]),forward,np.array([-forward[1],forward[0]])


def road(s,left=0.):
    q,_,n=frame(s)
    return tuple(q+left*n)


def street(x,y):
    t=axis().project(Point(x,y))-offset()
    base,_,n=frame(t)
    return t,float(np.dot([x,y]-base,n))

LOW,START,END=41.668,48.461,66.98
RIBS=(50.635,52.552,54.38,56.753,59.424,62.087,64.635,66.219)
TREES=(12.715,18.826,26.551,32.735,39.396,45.573,56.202,
       61.007,66.033,71.105,74.923,79.011,84.248,89.298,94.413,99.91,104.38)
# Vertical grade at finished road level. Ground under the road is lower.
PROFILE=[(-79.,6.91),(-71.,6.93),(-52.,6.58),(-41.,6.285),(-31.213,6.173),
         (-15.23,6.649),(-1.,7.078),(13.16,7.27),
         (24.546,7.121),(36.5,6.784),(45.039,6.539),(49.21,6.392),(54.71,6.281),
         (59.11,6.188),(65.977,5.971),(69.817,5.84),(76.03,5.561),(88.,4.05),
         (96.,3.14),(108.,2.09),(120.,1.218),(130.,.34),(140.,-.432),
         (146.,-.869),(155.,-1.36)]
HEIGHT=.094


def level(s):
    return np.interp(s,*np.array(PROFILE).T)


def crest(s):
    return np.interp(s,[START,54.77,58.93,63.42,END],
                     [9.071,8.921,8.802,8.695,8.507])


def distances(x,y):
    """Nearest curve station and signed transverse distance for a height grid."""
    from scipy.spatial import cKDTree
    from shapely import line_interpolate_point,get_coordinates
    u=np.linspace(0.,axis().length,round(axis().length/.145))
    xy=get_coordinates(line_interpolate_point(axis(),u))
    tangent=np.gradient(xy,axis=0)
    tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    data=np.c_[x.ravel(),y.ravel()]
    _,n=cKDTree(xy).query(data)
    delta=data-xy[n]
    along=u[n]-offset()+np.sum(delta*tangent[n],axis=1)
    left=delta[:,1]*tangent[n,0]-delta[:,0]*tangent[n,1]
    return along.reshape(x.shape),left.reshape(x.shape)
