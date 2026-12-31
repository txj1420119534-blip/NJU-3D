"""Transitions from the fixed gates into the resected central Jinling deck.

Use a tangent at either end of each connection. Retain legacy centreline
samples only for the random distributions of generic objects. Siting,
geometry, exported lanes and walks all use the relocated roadway.
"""
import dining as d
from east_grid import LEGACY,AXIS,SHIFT,WEST,EAST

LOW,HIGH=-162.5,173.5
SOUTH=d.world(AXIS,LOW)
NORTH=d.world(AXIS,HIGH)
OLD_S=d.world(LEGACY,LOW)
OLD_N=d.world(LEGACY,HIGH)
SOUTH_GRIP=-235.912
NORTH_GRIP=(-655.,94.)


def easing(t):
    t=max(0.,min(1.,t))
    return t*t*(3.-2.*t)


def shift(y):
    # Keep the last full chord straight. A tangent on the analytic
    # curve alone leaves a wedge under a flat-ended polygonal buffer.
    return SHIFT*easing((y-SOUTH_GRIP)/(LOW-5.5-SOUTH_GRIP))


def approach():
    return [d.world(LEGACY,-301.),*(d.world(LEGACY+shift(y),y)
            for y in (SOUTH_GRIP,-231.,-224.,-217.,-210.,-203.,-196.,-189.,-182.,-175.,-168.,LOW))]


def rise():
    # Cubic with endpoint directions parallel to the two existing slabs.
    x,y=NORTH
    u,v=NORTH_GRIP
    span=v-y
    row=[]
    for i in range(13):
        t=i/12.
        a=1.-t
        row.append((x*a**3+3*(x-span*d.S/d.C/3.)*a*a*t+
                    3*(u-span/141.)*a*t*t+u*t**3,y+t*span))
    # Short straight lead-ins align the two caps of the tessellated lane.
    row.insert(1,(x-1.18*d.S/d.C,y+1.18))
    row.insert(-1,(u-1.18/47.,v-1.18))
    return row


def tie(xy,heights,start,sign):
    import numpy as np
    _,y=d.local(*xy.T)
    t=np.clip(1.-(y-start)*sign/3.6,0.,1.)
    # Tuck the 12 mm return under the deck by 1 mm. Independent float32
    # tessellations would otherwise reveal the buried lane at exact ties.
    return heights+(d.Z-.001-heights)*t*t*(3.-2.*t)


def surface(y):
    # The unshifted gate sill (1.172) is 6 mm above this underlay.
    # Rise to the calibrated dining street over the following 72 m.
    import numpy as np
    t=np.clip((y-SOUTH_GRIP)/72.2,0.,1.)
    return 1.166+(d.Z-.001-1.166)*t*t*(3.-2.*t)


def embankment(s):
    """Restore the roadbed after the general erosion of the Xing Lake rim."""
    import numpy as np
    u,v=d.local(s.xx,s.yy)
    run=np.clip((v-SOUTH_GRIP)/(LOW-5.5-SOUTH_GRIP),0.,1.)
    x=LEGACY+SHIFT*run*run*(3.-2.*run)
    def weight(k):
        t=np.clip(k,0.,1.)
        return t*t*(3.-2.*t)
    # Stop short of the fitted basin and the ball field. Give the
    # bicycle shelter its own flat return on the gate's eastern side.
    edge=np.maximum(x+11.987,-16.22-20.*weight((v+253.24)/14.))
    mix=weight((u-x+15.)/4.)*weight((edge+6.1-u)/6.1)
    mix*=weight((v+280.)/9.)*weight((-146.-v)/16.)
    z=surface(v)-.089
    s.zz+=(z-s.zz)*mix


def south(s):
    from shapely import LineString
    from ribbons import lane,cover
    # A single triangulated strip connects the existing gate to the deck.
    # Preserve the longitudinal grade independently of DEM step.
    line=LineString(approach())
    lane(s,"金陵大道",line,15.61)
    s.reserve[-1]=LineString([d.world(LEGACY,-301.),OLD_S]).buffer(15.61/2.+1.15)
    top=LineString([*line.coords,d.world(AXIS,LOW+.012)]).buffer(15.61/2.,cap_style="flat")
    cover(s,s.p,top,"concrete",.066,adjust=lambda xy,h:surface(d.local(*xy.T)[1]))
    s.road("金陵大道",[SOUTH,NORTH],11.4,"concrete",False,offset=.059)
    s.reserve[-1]=LineString([OLD_S,OLD_N]).buffer(11.4/2.+1.15)


def north(s,rest,entries,width,offset,*,continue_to_gate=False):
    import shapely as sh
    from ribbons import lane,cover
    knots=rise()
    lane(s,"金陵大道",sh.LineString([*knots,*rest]),width)
    reserve=[OLD_N,NORTH_GRIP]
    s.reserve[-1]=sh.LineString([*reserve,*rest]).buffer(width/2.+1.15)
    # Only full layouts model the Yun Lake bends as separate ribbons.
    # Small previews need this strip to reach the far end of the route.
    tail=rest if continue_to_gate else rest[:1]
    route=sh.LineString([d.world(AXIS,HIGH-.012),*knots,*tail])
    if not continue_to_gate:
        s.reserve.append(sh.LineString([*reserve,rest[0]]).buffer(width/2.+1.15))
    top=route.buffer(width*.5,cap_style="flat")
    curb=top.difference(route.buffer(width*.5-.24)).difference(entries)
    cover(s,s.p,top,"service",offset,adjust=lambda xy,h:tie(xy,h,HIGH,1))
    cover(s,s.grades,curb,"edge",offset+.029)


def seeds(rows):
    """Give the generic nursery the same sequences as before registration."""
    result=[]
    import rear_lane
    for row in rows:
        row=rear_lane.seeds(row)
        if not row["width"]:continue
        p=row["points"]
        if row["name"]=="金陵大道":
            if tuple(p[-1])==SOUTH:
                old=[d.world(LEGACY,-301.),d.world(LEGACY,SOUTH_GRIP),OLD_S]
                p=[[round(v,4) for v in pt] for pt in old]
            elif abs(p[0][0]-SOUTH[0])+abs(p[0][1]-SOUTH[1])<.001:
                p=[[round(v,4) for v in pt] for pt in [OLD_S,OLD_N]]
            elif tuple(p[0])==NORTH:p=[OLD_N,NORTH_GRIP,*p[len(rise()):]]
        result.append(dict(row,points=p))
    return result
