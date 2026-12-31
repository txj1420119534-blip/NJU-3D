"""The path under the six rear stairs, in dining coordinates.

Keep imagery-derived edge estimates independent of the grade mesh and of
the uncorrected plan lines used to seed distant background trees.
"""
from math import pi,cos,sin
import numpy as np

import dining as d
import rear as g
import residence as r

WEST_GATE=61.6
WIDTH=4.696
SOUTH=-173.917
RADIUS=5.662
ARC=(60.657,163.657)
NORTH=ARC[1]+RADIUS
OFFSET=.082
# East side of the north and south courts. No curb higher than the deck.
SPINE=[(63.966,SOUTH),(63.966,-64.744),(64.034,-58.114),
       (64.318,-49.28),(64.92,-35.87),(65.104,-19.64),
       (65.446,26.012),(65.588,44.821),(65.754,59.513),
       (65.996,84.774),(66.128,106.71),(66.226,125.58),
       (66.319,149.21),(66.319,ARC[1])]
AXIS=SPINE+[(ARC[0]+RADIUS*cos(t*pi/48),ARC[1]+RADIUS*sin(t*pi/48))
             for t in range(1,25)]
CAP=[d.local(-651.,24.49),(-18.71,172.088),(7.522,170.358),
     (25.183,169.681),(41.41,169.346),AXIS[-1]]
CROSS=[d.local(-651.,-100.5),(-21.6,47.094),(8.678,46.817),(51.,46.605),(65.608,46.51)]
SPUR=[(48.191,169.201),d.local(-570.906,52.)]
# Unidentified trees and lamps are omitted where they would occupy the
# evidence-based cross section. Retain one high-level station per old root.
TREES=[(70.923,53.482),(70.164,70.571),(70.721,89.117),(70.588,105.791),
       (70.711,122.864),(70.891,141.231),(71.003,154.428)]
# Side stair on 19, looking down toward a dark recess under the lowest band.
# Only the mouth, first portion, and outer cheek are visible.
WELL_X=g.face(19)[0]-g.size(19)[0]
WELL_Y=g.face(19)[1]-g.size(19)[1]
WELL_W,WELL_L,WELL_D,WELL_COUNT=1.354,2.592,1.442,9
WELL_START=WELL_Y-WELL_L
WELL_END=WELL_Y+1.002

# Additional secondary vertices on the terrain are allowed after the
# regular grid used by the viewer. The primary grid remains continuous.
def void():
    from shapely import Polygon
    u=WELL_X
    v=WELL_X+WELL_W+.087
    a,b=WELL_START-.061,WELL_END-.017
    return Polygon([d.world(x,y) for x,y in ((u-.014,a),(v,a),(v,b),(u-.014,b))])


def row(i):
    _,_,y,*_=r.layout(i)
    return [(WEST_GATE-.097,y),(east(y),y)]


def east(y):
    return float(np.interp(y,[a[1] for a in SPINE],[a[0] for a in SPINE]))


def survey():
    # Surveyed centre, back step count, walk height at the toe.
    return [(*g.face(i)[:2],*g.flight(i)[:2],g.GRADE[i]) for i in g.STAIRS]


def levels():
    marks=[(-175.,-.004)]
    for i in g.STAIRS:
        x,y,_=g.face(i)
        a,b={16:(9.45,10.54),18:(10.69,23.18),19:(23.15,11.431),21:(13.631,24.98)}.get(i,(11.03,11.03))
        marks.extend(((y-a,g.GRADE[i]),(y+b,g.GRADE[i])))
    marks.extend(((199.,-.005),(205.,-.005)))
    return tuple(zip(*marks))


def junction(s):
    """Ease the road across the northern rim of Xing Lake.

    Interpolate between the heights at Jinling Avenue and the first
    eastern rise. Keep the footpath and the building aprons to either
    side. lake_edges.recess clips the underlying bed afterwards.
    """
    from kongzi import WEST
    x,y=d.local(s.xx,s.yy)
    (u,v),(e,n)=map(lambda pt:d.local(*pt),WEST[:2])
    transverse=y-(v+(x-u)*(n-v)/(e-u))
    def ramp(a):
        q=np.clip(a,0.,1.)
        return q*q*(3.-2.*q)
    weight=ramp((x+24.)/14.)*ramp((141.-x)/25.)
    # Stop short of the independent north footpath. The east side
    # extends further over the bank where no path lies underneath.
    east=ramp((x-34.78)/13.21)
    weight*=ramp((transverse+10.33+1.55*east)/(4.94-1.22*east))
    weight*=ramp((16.-transverse)/9.78)
    target=d.Z-.112-2.322*ramp((x-58.64)/66.19)+.002*transverse
    s.zz+=weight*(target-s.zz)


def grade(s):
    """Raise the northward verges. Drainage and exact levels are estimates."""
    x,y=d.local(s.xx,s.yy)
    # Do not raise the surveyed entrance slabs or the rear of the hall.
    # The ramps start behind the last room bays and under the cross lanes.
    def ramp(q):
        k=np.clip(q,0.,1.)
        return k*k*(3.-2.*k)
    low=ramp((y+42.)/14.)*ramp((38.-y)/10.)
    offset=low*13.
    start=34.+offset
    edge=51.5+offset*.721
    weight=ramp((x-start)/(edge-start))*ramp((84.4-x)/11.8)
    weight*=ramp((y+176.)/11.)*ramp((200.-y)/24.)
    link=np.interp(y,*levels())+d.Z-OFFSET
    s.zz+=weight*(link-s.zz)


def replaces(x,y):
    if not -576.<x<-531. or not -320.<y<56.:return False
    u,v=d.local(x,y)
    return 54.<u<79.2 and SOUTH-1.<v<177.5 or 47.<u<54. and 166.<v<202.


def seeds(row):
    # This metadata is consumed only by the old planting and light loops.
    saved=row.get("rear_seed")
    if saved is None:return row
    width,points=saved
    return dict(row,width=width,points=points)


def run(i,side):
    x,y,_=g.face(i)
    u=east(y)
    a=u-x
    return [(u,y+side*b) for b in (12.7,8.16,5.11,3.677)]+[
        (u-.187,y+side*2.385),(u-.742,y+side*1.274),
        (u-1.475,y+side*.423),(x+min(a-2.14,3.449),y+.047*side),
        (x+2.827,y),(x+2.113,y),(x+1.514,y),(x+1.009,y)]


ROWS=survey()
META=dict(origin=[d.X,d.Y,d.Z,d.ANGLE],rows=ROWS,
          flight=[g.FL,g.DEPTH,g.GO,g.CLEAR,g.CAP],
          closed=[WELL_X,WELL_W,WELL_START,WELL_END])
WALKS=[
    ("RearSteps","18 幢 · 从竹林边登上八级石阶",.823,run(18,1)),
    ("RearDown","18 幢 · 下阶向南望 17 幢",.823,list(reversed(run(18,-1)))),
    ("RearSide","19 幢 · 经过下沉口走向楼梯间",.845,run(19,-1)),
    ("RearTop","21 幢 · 从上平台下到竹坡脚",.774,list(reversed(run(21,1)))),
    ("RearLane","公寓东路 · 从孔子路到 21 幢北弯",1.427,
     [AXIS[0],(63.963,-165.05),(63.876,-143.91),(63.993,-119.61),(63.873,-97.2),
      *SPINE[1:-1],*AXIS[len(SPINE)-1::4],*reversed(CAP[2:-1])]),
    ("RearTurn","21 幢北侧 · 向北接校医院东路",1.211,
     [(66.242,144.79),(66.287,155.87),*AXIS[len(SPINE)-1::4],
      (56.282,169.313),(52.72,169.318),(50.832,169.7),(49.37,170.73),
      (48.444,172.386),(48.267,174.389),(48.352,180.36),(48.544,189.641),
      SPUR[-1],d.local(-570.751,61.51)])]
KEYS={row[0] for row in WALKS}


def level(x,y,ground):
    u,v=d.local(x,y)
    for a,b,n,rise,z in ROWS:
        delta=u-a
        if -.01<=delta<=g.DEPTH+g.GO and abs(v-b)<=g.CLEAR*.5:
            return d.Z+z+rise*min(n,max(0.,.5+(g.DEPTH-delta)/g.GO))
    return ground+OFFSET


def gaze(key,x,y,z,u,v,h,s,blend):
    a,b=d.local(x,y)
    if key in ("RearDown","RearTop"):
        h=z-.356-1.036*blend(s,5.1,1.3)
    elif key in ("RearSide","RearSteps"):
        # Look at the pane before turning to face the double doors.
        u-=1.344*blend(s,0.,4.846)*blend(s,10.851,6.)
        h=z+.11+.694*blend(s,13.,8.)*blend(s,3.,7.)-1.014*blend(s,12.39,16.1)
    if key in ("RearLane","RearTurn"):
        for x1,y1,_ in (g.face(i) for i in g.STAIRS):
            delta=(1.-blend(abs(b-y1),2.,17.46))*blend(a,58.,62.)
            u-=2.721*delta
            h+=1.118*delta
        h-=.297*blend(b,159.,171.)
    return u,v,h



def cameras(c):
    for i in g.STAIRS:
        x,y,h=g.face(i)
        grade=g.GRADE[i]
        c.camera(f"Rear{i}Door",f"{i} 幢 · 竹坡一侧的后门"+("" if i==18 else "，局部推定"),
                 d.world(east(y)+1.071,y,grade+1.66),d.world(x,y,2.478),15.69)
    for key,title,eye,aim,lens in (
        ("18Turn","18 幢 · 从北面转入门前",(64.123,-57.,1.978),(58.827,-69.46,3.118),21.56),
        ("18Down","18 幢 · 平台俯视",(59.062,-69.49,g.FL+1.66),(62.701,-69.86,.52),17.3),
        ("19Side","19 幢 · 南侧楼梯间",(62.225,42.166,1.814),(57.08,55.61,4.35),23.57),
        ("19Well","19 幢 · 侧面下沉口，深度推定",(57.836,50.748,2.),(57.826,52.78,-.397),17.47),
        ("TopDown","21 幢 · 由后门望北弯",(61.482,149.461,g.FL+1.66),(65.993,152.947,1.033),17.88),
        ("North","21 幢 · 北面架空段",(64.711,165.637,2.506),(56.533,155.92,3.381),20.461),
        ("Bend","公寓东路 · 北端回弯",(66.317,160.58,2.515),(60.787,169.18,2.199),18.124),
        ("Clinic","从北弯望校医院东路",(48.342,173.258,2.49),(48.526,196.347,3.041),24.74),
        ("Air","东侧六幢 · 回望南侧楼群",(114.48,110.84,62.85),(43.412,-25.83,6.324),23.734),
        ("Rim","孔子路 · 回望星湖北岸",(63.891,-163.46,1.692),(64.3,-177.621,.843),21.218),
        ("Junction","孔子路 · 向西望公寓东路和金陵大道",(80.317,-173.935,1.111),(47.24,-173.263,1.427),23.7),
        ("South","东路南口 · 向北",(63.966,-167.67,1.685),(62.41,-116.42,4.872),23.874)):
        c.camera("Rear"+key,title,d.world(*eye),d.world(*aim),lens)
    # Separate the long wing and the round foyer from its neighbours.
    for i,x,y,z,span in (
        (16,25.544,-143.193,12.646,52.61),(17,25.544,-99.596,12.463,52.61),
        (18,27.227,-68.605,12.347,52.61),(19,27.615,74.217,11.666,52.4),
        (20,27.55,118.683,13.746,55.9),(21,29.462,149.993,13.572,55.9)):
        for side,name,dx,dy in (("E","东",1,0),("W","西",-1,0),("N","北",0,1),("S","南",0,-1)):
            c.camera(f"Rear{i}{side}Ortho",f"公寓 {i} 幢 · {name}面",
                     d.world(x+120*dx,y+120*dy,z),d.world(x,y,z),ortho=span if dx else 80.9)
