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
LINKS={9:(14.678,10.038),10:(8.687,.591)}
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
            ("RidgeEntry","九舍 · 从小坡入凹廊",.857,entry(9,0,0,8.057)),
            ("RidgeReturn","十舍 · 出门沿平台北望",.847,entry(10,1,1,7.997)[::-1])]


def height(data,x,y,base):
    h=e.height(data,x,y)
    return h if h is not None else base+.025
