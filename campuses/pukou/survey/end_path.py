"""Short return around the last residence. 2024 guide, provisional levels.

House axes are in local dining coordinates. The centreline of the curved
road is stored in the main avenue frame to match its existing end ties.
"""
from math import floor

import dining as d
import jinling_lane as jl
import end_house as e

# The old western service lane turns just short of the line under the trees.
SOUTH=24.11
NORTH=66.30
CUT=13.82
WEST=[(-751.,CUT),(-751.,SOUTH),(-751.18,30.361),(-751.68,33.927),
      (-752.98,39.82),(-753.55,43.811),(-753.772,47.642),
      (-753.782,51.386),(-753.668,55.046),(-753.382,58.841),
      (-752.877,61.341),(-751.88,63.606),(-750.477,65.112),
      (-748.624,65.987),(-746.716,NORTH),(-735.,NORTH),(-655.238,NORTH)]
TIE=[(-751.,SOUTH),(-702.351,SOUTH),(-668.233,SOUTH),(-655.607,SOUTH)]
BAND=4.22
WIDTH=3.8
PAVING=.084
X=e.ROOF[0]-e.ROOF[2]
Y=e.ROOF[1]+e.ROOF[3]/2+e.ROOF[8]
ORIGIN=d.world(X,Y)
BASE=2.684
TOP=d.Z+e.FLOOR
COUNT=6
GO=.337
RISE=(TOP-BASE)/COUNT
HEAD=-1.953
TOE=HEAD-GO*(COUNT-1)
HALF=1.385
STOP=-1.159


def world(u,t,h=None):
    return d.world(X+t,Y-u,h)


def coords(x,y):
    a,b=d.local(x,y)
    return Y-b,a-X


def height(u,t):
    if abs(u)>HALF or t<TOE or t>.0:return None
    n=min(COUNT,1+floor((t-TOE)/GO))
    return BASE+n*RISE


def gate():
    import shapely as sh
    # Existing 11 m carriageway, including the path on its eastern flank.
    return sh.union_all([sh.box(-664.1,NORTH-2.159,-655.11,NORTH+2.159),
                         sh.box(-655.45,49.884,-647.36,54.116),
                         sh.box(-664.1,22.,-647.36,37.7)])


def side(legacy=False):
    import shapely as sh
    return sh.LineString([jl.OLD_N,jl.NORTH_GRIP] if legacy else jl.rise())


def ground():
    import shapely as sh
    return sh.union_all([
        sh.LineString(WEST).buffer(BAND*.5,cap_style="flat",join_style="round"),
        sh.LineString(TIE).buffer(WIDTH*.5,cap_style="flat"),
        sh.Polygon([world(u,t) for u,t in ((-2.14,-7.7),(2.14,-7.7),(2.14,-.061),(-2.14,-.061))])
    ]).buffer(.923,quad_segs=6).buffer(-.923,quad_segs=6)


def footprint(legacy=False):
    import shapely as sh
    # Do not duplicate the flat top of Jinling Avenue at its north tie.
    east=side(legacy).buffer(5.5,cap_style="flat")
    a,b=(-44.15,-28.18) if legacy else (jl.WEST,jl.EAST)
    apron=sh.Polygon([d.world(x,y) for x,y in
           ((a,162.),(b,162.),(b,173.5),(a,173.5))])
    return ground().difference(sh.union_all([east,apron]))


def within(x,y):
    return (-758.<x<-659. and 21.<y<69.94) or (-663.66<x<-645.99 and 22.01<y<37.89)


def guide(top):
    import shapely as sh
    return dict(origin=(*ORIGIN,d.C,d.S),flight=(HALF,TOE,GO,COUNT,BASE,RISE,STOP),
                paving=PAVING,surface=[(p.bounds,[list(t.coords) for t in (p.exterior,*p.interiors)])
                    for p in sh.get_parts(top) if p.area>1.e-6])


KEYS=("Jinling25Way","Jinling25Exit")


def walks():
    t=world(0.,STOP)
    door=[world(0.,u) for u in (-5.01,-4.08,-3.69,-3.22,-2.83,-2.39,-1.945,-1.534)]
    a=[(-655.677,12.584),(-655.616,17.987),(-656.124,20.723),(-657.579,22.626),
       (-659.823,23.707),(-663.746,24.053),*TIE[1:2],(-736.716,24.11),
       (-746.224,24.11),(-748.487,24.414),(-750.124,25.494),(-750.789,26.84),
       (-751.046,28.764),*WEST[2:7],(-753.466,49.016),(-752.722,50.063),
       (-751.983,50.492),*door,t]
    b=[t,*door[::-1],(-751.956,50.686),(-752.931,51.20),(-753.529,52.69),
       *WEST[8:-1],(-704.926,66.3),(-680.973,66.3),(-665.317,66.3),
       (-661.08,66.486),(-658.714,67.191),(-656.65,68.572),(-655.514,70.518),
       (-655.221,73.141),(-655.,94.),(-654.934,106.739)]
    return [(KEYS[0],"金陵大道 · 25 幢南面至西阶推定入口",1.321,a),
            (KEYS[1],"25 幢西阶 · 由云湖南岸回大道",1.416,b)]


def prepare(value):
    if not value:return None
    import yun_steps
    return yun_steps.prepare(dict(paving=[(value["paving"],*s) for s in value["surface"]]))


def level(layers,x,y,ground):
    import shapely as sh
    h=height(*coords(x,y))
    if h is not None:return h
    for offset,(l,b,r,t),poly in layers:
        if l<=x<=r and b<=y<=t and sh.contains_xy(poly,x,y):return ground+offset
    u,v=d.local(x,y)
    if jl.WEST<=u<=jl.EAST and v<=173.5:return d.Z
    return ground+.073


def gaze(key,x,y,z,p,q,h,blend):
    from math import sin,cos
    u,t=coords(x,y)
    if key==KEYS[0]:
        m=blend(y,23.41,24.02)*blend(x,-669.,-688.)*blend(x,-747.,-736.)
        q+=1.476*m
        h+=1.927*m
        if t<.0 and y>45.:
            # Turn along the landing at the closed leaves.
            k=blend(t,-4.268,STOP)
            g=blend(y,45.242,49.397)
            i,j=world(u+3.649*sin(k*1.936),t+3.649*cos(k*1.936))
            p+=g*(i-p)
            q+=g*(j-q)
            h+=g*(z+.631-.942*k-h)
    else:
        m=blend(x,-749.,-735.)*blend(x,-665.,-677.)
        q+=2.391*m
        h-=.357*m
        h-=.974*blend(y,56.,51.)*blend(t,-5.547,-1.789)
    return p,q,h
