"""Side streets, terraces and entry walks on the western dorm hill.

The lane through 9 is constrained by the west oblique and Lixing steps.
Only the ends of the lane through 10 are visible. The intervening grades
and the covered passages behind the trees remain adjustable.
"""
from functools import lru_cache

import numpy as np
import shapely as sh

import gables as g
import palm
import student_entries as e

KEY="ridgeways"
LINES={
    9:((-487.739,52.632),(-472.44,52.388),(-458.63,52.16),(-450.89,52.062),
       (-446.39,52.083),(-441.15,51.794),(-436.89,51.447),(-433.16,51.437),(-428.249,51.436)),
    10:((-487.292,86.071),(-476.62,85.818),(-464.448,85.492),(-455.18,85.726),
        (-448.14,86.016),(-439.35,86.624),(-433.12,87.022),(-425.75,87.691))}
WIDTH={9:2.546,10:2.595}
LEVELS={
    9:((-485.,4.536),(-480.,5.133),(-473.14,6.014),(-460.,6.096),(-455.08,6.021),
       (-451.53,5.884),(-446.39,5.677),(-441.15,5.311),(-436.89,4.754),
       (-433.16,4.29),(-431.35,palm.UP),(-428.,palm.UP)),
    10:((-485.,4.047),(-479.,4.754),(-470.,6.024),(-462.,6.142),(-454.,6.045),
        (-447.,5.737),(-440.,4.945),(-435.,4.269),(-431.4,3.837),(-428.,3.502))}
# u at the launch of each path, measured from the origin of its wing.
LINKS={9:(14.678,14.288),10:(8.687,.591)}
NAMES={9:"九舍小坡",10:"十舍北径"}
WEST=sh.LineString([(-489.,-44.),(-487.,108.),(-489.,252.)]).buffer(3.6,cap_style="flat")


def center(i,x):
    return np.interp(x,*zip(*LINES[i]))


def at(i,x):
    return np.interp(x,*zip(*LEVELS[i]))


def valley(s):
    """Interpolate the col between the two halls, under both street widths."""
    for i,lo,hi in ((9,48.,56.),(10,84.,92.)):
        if s.step==8 and i==10:lo=80.
        mask=(s.xx>=-480.)&(s.xx<=-432.)&(s.yy>=lo)&(s.yy<=hi)
        x,y=s.xx[mask],s.yy[mask]
        target=at(i,x)-.188
        # Keep the shoulder of the through route clear.
        if i==10:
            target-=np.clip((x+439.)/7.,0.,1.)*np.clip((y-83.)*.046,0.,.301)
        target=np.where(x==-432.,np.minimum(target,s.zz[mask]),target)
        s.zz[mask]=target
        # The two approaches leave the main road at its actual level.
        # Blend toward the first unpaved node west of the hill.
        if s.step==4:
            mask=(s.xx==-484.)&(s.yy>=lo)&(s.yy<=hi)
            s.zz[mask]=at(i,-484.)-.178
    # Stay below the two fixed bicycle slabs, including the uphill
    # corners where the uncut shoulder rose through the concrete.
    mask=(s.xx>=-460.)&(s.xx<=-456.)&(s.yy==48.)
    s.zz[mask]=np.minimum(s.zz[mask],5.826)
    mask=(s.xx>=-452.)&(s.xx<=-440.)&(s.yy==80.)
    s.zz[mask]=np.minimum(s.zz[mask],5.781)


def routes(i):
    for j,u in enumerate(LINKS[i]):
        x,y=g.place(i,j,u,e.HIGH)
        yield j,u,sh.LineString([(x,y),(x,center(i,x))])


@lru_cache(maxsize=4)
def apron(i):
    span=[g.place(i,j,u,e.HIGH) for j in range(g.count(i))
          for u in (e.MIDS[0]-1.31,e.MIDS[1]+1.31)]
    patch=sh.LineString(span).buffer(e.HIGH-e.FOOT+.082,cap_style="flat")
    for _,_,line in routes(i):
        patch=patch.union(line.buffer(1.071,cap_style="flat"))
    return patch


@lru_cache(maxsize=4)
def strip(i):
    trunk=sh.LineString(LINES[i]).buffer(.5*WIDTH[i],cap_style="flat")
    # Add a splay on the east where the hedge stops by the main road.
    x,y=LINES[i][-1]
    shoulder=sh.Polygon([(x-5.51,y-.666),(x-2.302,y-2.271),(x,y-2.598),
                         (x,y+2.61),(x-2.451,y+2.086),(x-6.116,y+.791)])
    return trunk.union(shoulder)


@lru_cache(maxsize=4)
def pavement(i):
    shape=strip(i).union(apron(i)).buffer(.219,quad_segs=4).buffer(-.219,quad_segs=4)
    return shape.simplify(.005).difference(WEST).difference(palm.road())


def openings():
    return sh.union_all([sh.LineString(line).buffer(.5*WIDTH[i]+.185) for i,line in LINES.items()])


def entry(i,j,k,stop=6.527):
    _,u,leg=list(routes(i))[j]
    mid=e.MIDS[k]
    d=mid-u
    pos=lambda a,b:g.place(i,j,a,b)
    points=[leg.interpolate(leg.length*q).coords[0] for q in (1.,.64,.34)]
    points.append(pos(u,e.HIGH+.643))
    if abs(d)>1.16:
        side=1. if d>0. else -1.
        points.extend([pos(u+side*.251,e.HIGH+.174),pos(u+side*.87,e.HIGH),
                       pos(mid-.86*side,e.HIGH),pos(mid-.284*side,e.HIGH-.153)])
    points.extend([pos(mid,e.HIGH-.557),pos(mid,e.FOOT+.082),pos(mid,e.FOOT-.95)])
    if stop<8.47:points.append(pos(mid,8.711))
    points.append(pos(mid,stop))
    return points


def walks():
    up=[(-426.446,51.44),*LINES[9][-2::-1]]
    down=[*LINES[10][:-1],(-426.054,87.673)]
    circuit=[*up[2:-1],(-484.289,52.602),(-485.921,52.724),
             (-486.939,53.079),(-487.491,53.982),(-487.68,55.892),(-487.607,62.146),
             (-487.446,76.294),(-487.316,82.875),(-487.147,84.417),(-486.57,85.445),
             (-485.695,85.912),(-483.414,85.986),*down[1:-1],(-428.625,87.385),
             (-427.224,87.335),(-426.433,86.96),(-425.953,86.196),(-425.976,84.46),
             (-426.364,81.093),palm.LINE[16],palm.LINE[15],palm.LINE[14],(-428.375,53.756),
             (-428.764,52.459),(-429.439,51.748),(-430.276,51.483),(-433.16,51.437)]
    circuit.append(circuit[0])
    return [("RidgeRise","力行馆西 · 沿九舍背后至西山路",1.222,up),
            ("RidgeFall","西山路 · 沿十舍下坡",1.208,down),
            ("RidgeLoop","九舍上坡 · 西山路转十舍回力行馆",1.258,circuit),
            ("RidgeShed","九舍 · 从车棚下走回小坡",.862,[
                (-456.176,48.251),(-456.174,49.11),(-456.176,49.956),
                (-456.165,50.677),(-456.022,51.344),(-455.691,51.844),
                (-454.925,52.017),(-452.346,52.071),(-446.642,52.012)]),
            ("RidgeEntry","九舍 · 从小坡入凹廊",.857,entry(9,0,0,8.057)),
            ("RidgeReturn","十舍 · 出门沿平台北望",.847,entry(10,1,1,7.997)[::-1])]


def height(data,x,y,base):
    h=e.height(data,x,y)
    return h if h is not None else base+.025

# Corner coordinates, service side to the north. Footprints are estimates.
COURT="hillcourt"
GREEN="hillgreen"
# x0, x1, y0, y1, floor, parapet. The facade below the eaves is
# inferred by analogy with 3_b (8) and 3-11_b (11).
HUTS={
    9:(-449.365,-443.892,46.809,48.462,5.762,8.451),
    10:(-448.821,-441.303,80.836,83.444,5.904,8.883)}
# x0, x1, y0, y1, slab, outer and inner eave, bays, colour
SHEDS=(
    (-459.144,-453.175,47.067,49.473,5.915,8.059,8.398,3,"canopy_weathered"),
    (-453.171,-449.477,46.777,49.539,5.915,8.263,8.573,2,"canopy_cyan"),
    (-451.31,-448.946,80.707,83.316,5.903,8.284,8.509,1,"canopy_cyan"))
RED=(-444.081,49.644,5.572,7.372)
BUMP_X=-440.831
# Wall reference is the outside edge before the stone capping.
BANK9=((-430.247,36.683,5.844),(-430.623,41.226,5.854),
       (-430.958,46.853,5.873),(-431.353,47.912,5.882),
       (-432.315,48.874,5.925),(-433.714,49.492,5.964),
       (-436.713,49.716,6.036),(-437.907,49.803,6.113))

# 3-13 looking through the trees, and 3-01 from the Lixing steps.
# The east fence follows the old retaining edge of block 10.
BANK10=((-430.472,81.097,5.576),(-430.501,74.912,5.85),
        (-431.314,67.029,6.013),(-431.693,63.761,6.049),
        (-432.677,62.854,6.072),(-437.11,62.422,6.109),(-441.719,62.687,6.109))


def links():
    """Adjacent strips run from the open edge of the sheds to the road."""
    for index,(x,u,_,v,z,*_) in enumerate(SHEDS):
        i=9 if index<2 else 10
        yield f"bikes{index}",i,x+.006,u-.006,v-.013,z
    for i in (9,10):
        x,_,_,v,z,_=HUTS[i]
        # One rise from the foot of the exterior landing.
        yield f"stoop{i}",i,x+.161,x+1.572,v+.462,z-.062

# Upper surfaces behind BANK9 and BANK10 return towards the house.
# The final leg is screened by the tall trees in 3-01.
RETURN9=((-437.894,46.516),(-437.538,46.498),(-437.491,45.96),(-433.623,45.34),
         (-433.341,41.635),(-433.208,36.698))
RETURN10=((-441.691,64.785),(-434.431,64.928),(-433.884,66.71),
          (-433.025,71.322),(-432.937,77.716),(-432.974,80.973))
# The last two rows are interpolated between the mapped western edge
# and the two east mouths. Scale in the third value is illustrative.
ROW9=((-433.086,45.21,1.072),(-436.577,48.16,1.284),
      (-439.388,59.334,.64),(-447.882,58.39,.689),
      (-452.669,58.675,.948),(-457.818,58.362,.917),(-462.462,57.46,.916),
      (-468.195,57.944,1.033),(-472.492,56.953,.985),(-477.838,56.47,1.018),
      (-464.619,48.681,.919),(-470.577,49.085,.891),(-477.368,48.285,.986))
ROW10=((-431.762,82.923,.797),(-434.331,82.974,.932),(-437.279,82.767,.829),
       (-458.18,82.676,.948),(-463.252,82.055,.863),(-475.116,82.874,.86),
       (-478.731,89.458,1.027),(-471.329,90.314,.863),(-466.892,89.42,.924),
       (-462.085,89.348,.825),(-457.205,89.653,.886),(-451.978,89.623,.846),
       (-447.492,89.978,.74),(-442.552,90.017,.812),(-437.01,90.361,.807),
       (-432.33,90.858,.923))

# The leafless crown in V is bracketed by two evergreen clumps.
TREE=(-435.68,56.548,14.93)
# centre x, y, scale. The inner foliage bows over the stone wall.
BUSH9=((-431.47,38.117,.873),(-431.679,40.252,.868),(-431.929,42.068,.889),
       (-432.479,44.206,.942),(-432.822,46.195,.991),(-432.891,47.643,.841),
       (-434.494,47.724,.853),(-437.113,48.506,1.06),(-442.072,47.722,.549),
       (-431.526,54.716,.631),(-432.422,56.393,.823),(-434.176,57.756,.702),
       (-435.388,55.666,.841),(-437.486,56.289,.987),(-441.21,55.592,.864),
       (-444.547,57.407,.857),(-451.667,55.725,.971),(-461.02,55.511,.788))
BUSH10=((-432.625,65.463,.583),(-433.211,64.323,.684),(-434.826,63.721,.836),
        (-431.821,71.697,.577),(-431.741,76.122,.585),(-431.58,78.884,.679),
        (-432.321,82.328,.881),(-435.737,80.412,.731),(-430.773,91.163,.872))

# Low and medium hedge axes. Use planted edges with varying gaps
# instead of clipping a fixed rectangle around an entrance.
HEDGES=(
    # length increment, height/radius class, control points in plan
    (.924,2,((-432.317,54.917),(-432.04,55.84),(-432.055,57.042),
              (-432.07,59.398),(-432.56,60.431),(-434.568,61.16))),
    (.93,1,((-432.923,54.272),(-437.696,54.394),(-443.758,54.564),
            (-450.825,54.846),(-461.044,55.197))),
    (1.282,0,((-461.228,55.612),(-466.738,55.83),(-474.935,55.392))),
    (.904,1,((-433.593,58.703),(-435.169,60.024),(-437.343,60.27),
             (-439.857,61.221),(-441.93,61.429))),
    (.713,2,((-431.796,40.21),(-431.925,43.21),(-432.443,45.979),
             (-432.916,47.541),(-434.137,48.337),(-437.086,48.748))),
    (.633,0,((-445.515,49.744),(-446.213,49.67),(-447.031,49.843))),
    (.863,1,((-431.869,82.467),(-435.116,83.781),(-440.361,84.105))),
    (1.283,1,((-431.207,90.333),(-436.536,89.905),(-442.644,89.578),(-452.821,89.133),
              (-459.996,88.949),(-469.285,89.626),(-476.641,89.196))),
    (1.047,0,((-462.437,83.044),(-460.849,83.445),(-457.492,83.251))),
    (.534,0,((-437.,48.788),(-435.218,48.61),(-433.81,48.506),(-432.91,47.841))))

# Western backdrop in V. The top line is constrained by the image.
# There is no species inventory or individual mapping under the crowns.
# x, y, absolute crown Z, prototype
WEST_ROW=(
    (-496.832,35.316,23.072,1),(-501.923,40.627,27.842,0),
    (-495.83,45.307,24.178,2),(-502.057,47.863,28.676,2),
    (-496.326,52.037,23.734,1),(-503.211,55.063,28.091,0),
    (-496.742,59.092,24.104,2),(-501.693,63.229,28.047,1),
    (-496.028,66.71,26.983,1),(-504.127,70.477,28.995,0),
    (-497.036,74.525,24.503,0),(-494.267,80.644,20.176,2),
    (-502.863,84.467,24.086,1),(-496.62,91.714,23.043,0),
    (-495.383,99.971,19.563,1))
