"""Local alignment and projected road markings at the main south gate.

See notes/frontage.md. Everything is in campus metres. The OSM survey
stays untouched. The fitted section is blended back to its original
centreline well before the second south entrance.
"""
from math import pi
import numpy as np
from shapely import LineString,box,union_all

from ribbons import cover,lane
from stations import ENTRY
from crosswalk import NORTH,WIDTH,SOUTH,CROSSINGS,GAPS

CENTRE=NORTH-WIDTH*.5
OFFSET=.077
RISE=.676
MOTORS=((-76.353,-454.446,-pi/2,"car_gray"),
        (77.916,-444.89,pi/2,"white"),
        (78.93,-448.42,pi/2,"silver"))


def weight(x):
    u=np.clip((182.-np.abs(x))/94.,0.,1.)
    return u*u*(3.-2.*u)


def grade(s,ramp):
    # Both 4 and 8 m grids have rows at -440 and -464. Keep the gate
    # plaza unchanged and rise on the pavement only. South of the road,
    # ease back into the exterior DEM before the first factory outline.
    x,y=s.xx,s.yy
    t=weight(x)*ramp((y+496.)/24.)*(y<-439.)
    z=ENTRY+RISE*np.clip((-440.-y)/(abs(SOUTH)-440.),0.,24./(abs(SOUTH)-440.))
    s.zz+=(z-s.zz)*t


def centreline(points):
    xs,ys=np.array(points).T
    if not np.all(np.diff(xs)>0):raise ValueError("Frontage is not west to east")
    x=np.unique(np.r_[xs,[-182.,-171.,-157.,-144.,-129.,-115.,-101.,-88.,
                         88.,101.,115.,129.,144.,157.,171.,182.]])
    y=np.interp(x,xs,ys)
    y+=(CENTRE-y)*weight(x)
    return LineString(np.stack((x,y),axis=1))


def road(s,points):
    line=centreline(points)
    lane(s,"学府路",line,WIDTH)
    top=line.buffer(WIDTH*.5,cap_style="flat")
    cover(s,s.p,top,"asphalt",OFFSET)
    # Do not run a kerb across either campus entrance, the two
    # pedestrian crossings or the existing Gaoke 5th Road junction.
    edge=top.difference(line.buffer(WIDTH*.5-.24))
    openings=[box(-48.,NORTH-.6,47.,NORTH+.6),
              box(-670.,-453.,-636.,-439.),
              box(58.7,SOUTH-.6,71.41,SOUTH+.6)]
    openings.extend(box(a,SOUTH-.5,b,SOUTH+.5) for a,b in GAPS)
    cover(s,s.grades,edge.difference(union_all(openings)),"edge",OFFSET+.029)
    # Reaches beneath the whole white stripe. The old overlay ended
    # abruptly at x=38, leaving a tall verge lamp on the blacktop.
    s.hard(0,-410.75,76,55.5,"aggregate",.071)
    cover(s,s.paths,box(-45.76,NORTH-.14,45.81,-432.685),"aggregate",.084)
    s.reserve.append(box(-45.76,NORTH,45.81,-432.68))
    # Paint following the actual road surface, oriented along traffic.
    # 1-01 shows both zebra crossings, faded on the east side.
    for x in CROSSINGS:
        for j in range(18):
            y=SOUTH+1.14+1.152*j
            s.strip(s.grades,(x-1.764,y),(x+1.764,y),.514,"paint")


def traffic(c,s):
    from motor import on_slope
    key=c.group("crossing","学府路 · 通勤车","prop","VR 1-01 / 1-12",(0.,CENTRE),
                "Illustrative traffic on fitted road, estimated grade and stance")
    on_slope(c,key,s,MOTORS,OFFSET)
    c.camera("RoadJunction","南一门与学府路交叉口",
             (-47.52,-510.708,ENTRY+81.99),(1.,-425.,ENTRY+.56),26.)
    for side,label,x in (("W","西",CROSSINGS[0]),("E","东",CROSSINGS[1])):
        c.camera("Road"+side,"学府路 · "+label+"侧过街",
                 (x,-436.163,ENTRY+1.678),(x,-452.,ENTRY+.507),20.)
    c.camera("RoadOpposite","学府路 · 从南侧人行道看双塔",
             (21.72,-466.094,ENTRY+2.647),(0.,-415.,ENTRY+3.82),29.8)
