"""Avenue verge, east approach and return streets of the Humanities block.

The old centre lines only seed the general nursery. The actual walks and
raised margins have their own geometry following the final terrain.
"""
from shapely import LineString,Polygon,union_all
from ribbons import cover
import humanities as h


PROFILES={"文科北支":(5.871,h.TOP_LINE),"文科西侧":(6.326,h.WEST_LINE),
          "文科东侧":(4.384,h.EAST_LINE),"文科南侧":(h.FRONT,h.SOUTH_LINE),
          "文科东门":(h.ACCESS,h.MAIN_GATE)}
Z=.076
KERB=.151
SLAB=.101
WALK=.107


def finish(c):
    names=set()
    for row in c.lanes:
        key=row["name"]
        if key in PROFILES:
            if key in names:raise ValueError(key)
            names.add(key)
            w,points=PROFILES[key]
            row.update(width=w,points=points)
    if names!={"文科北支","文科西侧","文科东侧"}:raise ValueError(names)
    for k,(w,points) in PROFILES.items():
        if k not in names:c.lanes.append(dict(name=k,width=w,points=points))


def rect(l,r,s,n):
    return Polygon([h.at(x,y) for x,y in ((l,s),(r,s),(r,n),(l,n))])


def surfaces():
    import star_verge
    # Leave the original line of parking bays on the east edge intact.
    avenue=star_verge.surfaces()[1]
    def sweep(points,w):
        return LineString(points).buffer(.5*w,cap_style="flat",quad_segs=6)
    base=union_all([sweep(q,w) for w,q in PROFILES.values()])
    # Rounded inside corners at the two south junctions. No end cap
    # outside the curbs of the crossing streets.
    front=base.union(avenue).buffer(2.37,quad_segs=6).buffer(-2.37,quad_segs=6)
    front=front.difference(avenue).intersection(base.buffer(2.52))
    toes=rect(h.ENTRY_X-2.53,h.RAMP_TOE+2.193,h.LANE,-8.548)
    ramp=rect(h.RAMP_TOE-.031,h.RAMP_TOE+2.193,-8.669,h.RAMP_Y+1.026)
    # Two narrower recesses and their shared path, plus the short cross
    # cut between the hedges. Its width is less certain under the canopy.
    spur=rect(80.513,83.714,6.437,9.405).union(rect(80.499,83.715,13.461,17.417))
    join=rect(82.151,83.811,6.554,27.064)
    cut=rect(83.747,89.215,7.497,8.628)
    landing=rect(80.425,82.334,h.DOOR_Y-3.934,h.DOOR_Y+3.934)
    return_walk=rect(-10.134,.255,h.DOOR_Y-3.837,h.DOOR_Y+3.837)
    path=union_all([toes,ramp,spur,join,cut,landing,return_walk])
    # Roadside pavement west of the Star. Its outer edge follows
    # the new lane, independent of the axis rotation of the building.
    edge=rect(89.12,96.9,-11.617,53.284).difference(avenue.buffer(-.07))
    edge=edge.difference(front.buffer(.002))
    outside=rect(-20.571,-14.879,-23.152,45.648)
    bike=rect(21.093,49.916,-20.49,-16.165)
    pad=union_all([outside,bike]).difference(front)
    path=path.difference(front)
    return front,path,edge,pad,avenue


def paving(s):
    front,path,edge,pad,avenue=surfaces()
    cover(s,s.p,front,"walk",Z)
    cover(s,s.paths,path,"plaza",Z)
    cover(s,s.paths,edge,"flag_grey",WALK)
    cover(s,s.paths,pad,"concrete",SLAB)
    # Cut the inner kerb as well as the path overlap at the east step.
    mouth=rect(80.461,82.388,h.DOOR_Y-3.883,h.DOOR_Y+3.883)
    opened=union_all([path,pad,mouth,avenue.buffer(.128),edge,rect(-41.,-10.,52.,64.),
                      rect(-29.,-13.,-55.,-44.),rect(76.,88.,-60.,-46.)])
    strip=front.difference(front.buffer(-.154,quad_segs=5)).difference(opened.buffer(.192))
    cover(s,s.grades,strip,"edge",KERB)
    # Crossing paving with slots at the west return (visible in 1-09).
    for i in range(9):
        slab=rect(-8.905+i*.821,-8.266+i*.821,9.642,10.81)
        cover(s,s.paths,slab,"flag_grey" if i%2 else "edge",SLAB)
    marks=[]
    for i in range(26):
        y=-22.866+2.71*i
        marks.append(rect(-20.427,-15.614,y,y+.091))
    marks.append(rect(-15.618,-15.518,-22.872,45.327))
    stripes=[rect(-11.424,-11.308,-5.842,26.81)]
    for i in range(7):
        y=-5.83+i*5.397
        stripes.append(rect(-11.434,-9.537,y,y+.097))
    cover(s,s.grades,union_all(stripes).intersection(front),"paint",Z+.005,False)
    cover(s,s.grades,union_all(marks).intersection(pad),"paint",SLAB+.004,False)
