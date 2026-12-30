"""West stand drawing in the internal avenue frame. Distances in metres."""
from math import radians,sin,cos

import fields as f

# Three-camera fit (roof centre on the ground plane, bearing and eave).
X,Y,ANGLE,H=-350.175073,209.520764,-.980813,7.237274
W,R=3.841621,12.339711
DIP,GUTTER=.559007,-1.225819
SETBACK,ROOM,OVER=.08,6.174537,2.083108
LOCAL=(X,Y,ANGLE,H,W,R,DIP,GUTTER,SETBACK,ROOM,OVER)
BIAS=(31.384506,40.859969,3.477004,19.087109)
C,S=cos(radians(ANGLE)),sin(radians(ANGLE))
# 3-05 lower face, corrected against the measured green apron edge.
DECK=1.265354
VERGE,RUN=1.131516,.644814
ROWS=4
SUB=3
STAIR=ROWS*SUB
DEPTH=VERGE+RUN*ROWS
AT=cos(radians(f.AZ))
TAN=sin(radians(f.AZ))/AT


def local(x,y):
    return C*(x-X)+S*(y-Y),C*(y-Y)-S*(x-X)


def world(u,v,h=None):
    xy=X+C*u-S*v,Y+S*u+C*v
    return xy if h is None else (*xy,h)


def toe(y):
    return f.X+f.WEST/AT-(y-f.Y)*TAN


def eave(u):
    t=(u-GUTTER)/((W if u>GUTTER else -W)-GUTTER)
    return H-DIP*(1.-t)

# The north and south units stop short of the podium. A longitudinal
# flight occupies their outer margin at the far end of each unit.
KEY="press"
SOUTH,NORTH=132.148,286.188
GAP=20.571
LAND=12.882
POST=9.173
OUT=-.814
WALL=1.048
SET=2.237
WID=1.706
PITCH=.282
PEDESTAL=12
RUNG=11
TREAD=.301
LOWEST=f.Z+.012
OUTSIDE=1.641
END_LIP=1.58
LANDING=1.584
WING=1.877
# Adopted coordinates in the folded-roof frame (u east, v north).
# The high window band and condenser follow the corrected 3-11 crop.
BACK=-W+SETBACK
FRONT=W-OVER
YARD=3.43886
THICK=.242
SILL,LINTEL=5.312,5.994
BAND=((-4.885,-2.728,2),(-2.035,1.503,4),(2.141,4.152,2))
VENT=(1.923,4.487)
PIER=-3.351
RIB=9.529
SUPPORT=10.744
DOOR=(-3.027,-1.188)
TRANSOM=YARD+2.457
CROSS=(147.327,165.182,183.217,235.619,253.381,271.543)


def xy(d,y,h=None):
    q=toe(y)-d,y
    return q if h is None else (*q,h)


def limits():
    return [(SOUTH,Y-GAP,1,CROSS[:3]),(Y+GAP,NORTH,-1,CROSS[3:])]


def strips():
    """Return surface strips ordered in Y with D positive toward the west.

    A strip has a straight eastern edge, a possibly slanted western edge,
    and a linear grade in Y. Step faces are vertical. Do not interpolate
    between the toe of a stair and the last tread in the 3D model.
    """
    import inlet as q
    data=[]
    def add(a,b,d,e,z,label):
        def edge(y):return toe(y)-q.east(y) if e is None else e
        def height(y):return z(y) if callable(z) else z
        cuts=sorted({*q.cuts(a,b),*[i for i in (160.,200.) if a<i<b]})
        for u,v in zip(cuts,cuts[1:]):
            if min(edge(u),edge(v))<d+.001:raise ValueError(("Empty tread",u,v,d,e))
            data.append((u,v,d,edge(u),edge(v),height(u),height(v),label))
    def stairs(y,side,d,e):
        for j in range(RUNG):
            a,b=sorted([y+side*j*TREAD,y+side*(j+1)*TREAD])
            add(a,b,d,e,DECK-(DECK-LOWEST)*j/RUNG,"outer")
    # The steep tiers rise on a slight north-south grade. Each third
    # of a seating step becomes a separate rise at the six openings.
    for lo,hi,side,mids in limits():
        end=lo if side==1 else hi
        edge=end+side*OUTSIDE
        inner=edge+side*RUNG*TREAD
        a,b=sorted([edge,end])
        add(a,b,0.,END_LIP,LOWEST,"foot")
        stairs(inner,-side,0.,END_LIP)
        # Keep the full stair width on the landing before narrowing
        # the seat runs. Otherwise a shoulder meets the first riser.
        turn=inner+side*LANDING
        def range_deck(y):return VERGE if (y-turn)*side>0. else END_LIP
        cuts=sorted({lo,hi,inner,turn,*[k+sign*WID/2 for k in mids for sign in (-1,1)]})
        for a,b in zip(cuts,cuts[1:]):
            mid=(a+b)/2
            start=range_deck(mid)
            if (mid-inner)*side>0.:
                add(a,b,0.,start,DECK,"front")
            count=STAIR if any(abs(mid-k)<WID/2 for k in mids) else ROWS
            # The last rise leads directly to the upper promenade.
            for j in range(count):
                z=lambda y:DECK+(q.top(y)-DECK)*(j+1)/count
                D=lambda i:start+(DEPTH-start)*i/count
                add(a,b,D(j),D(j+1) if j+1<count else None,z,"aisle" if count==STAIR else "seat")
    # The central landing is longer than the roof. Two flights parallel
    # to the track lead to the raised platform. Transverse flights
    # rise again into the two open porches.
    for side in (-1,1):
        edge=Y+side*LAND
        a,b=sorted([edge+side*RUNG*TREAD,Y+side*GAP])
        add(a,b,0.,SET,LOWEST,"foot")
        stairs(edge,side,0.,SET)
        a,b=sorted([edge,Y+side*GAP])
        add(a,b,SET,None,q.top,"return")
        a,b=sorted([edge,edge-side*1.396])
        add(a,b,OUT,SET,DECK,"podium")
        add(a,b,SET,None,q.top,"return")
        y=Y+side*POST
        a,b=y-WING/2,y+WING/2
        add(a,b,OUT,WALL,DECK,"podium")
        for j in range(PEDESTAL):
            z=lambda y:DECK+(q.top(y)-DECK)*(j+1)/PEDESTAL
            add(a,b,WALL+j*PITCH,WALL+(j+1)*PITCH if j+1<PEDESTAL else None,z,"porch")
        ends=sorted([y+side*WING/2,edge-side*1.396])
        add(*ends,OUT,WALL,DECK,"podium")
        add(*ends,WALL,None,q.top,"return")
    a,b=Y-POST+WING/2,Y+POST-WING/2
    add(a,b,OUT,WALL,DECK,"podium")
    add(a,b,WALL,None,q.top,"room")
    return data


def guide():
    return dict(toe=[toe(0.),TAN],end=[SOUTH,NORTH],stairs=[DECK,VERGE,RUN,ROWS,SUB],
                aisles=list(CROSS),porches=[Y-POST,Y+POST,WALL,PITCH],
                returns=[SOUTH+OUTSIDE,Y-LAND-RUNG*TREAD,Y+LAND+RUNG*TREAD,NORTH-OUTSIDE,
                         LOWEST,RUNG,TREAD],cells=[s[:-1] for s in PANELS])


def surface(x,y):
    if not SOUTH<=y<=NORTH:return
    d=toe(y)-x
    for a,b,start,u,v,low,high,k in PANELS:
        if a<=y<=b and d>=start:
            t=(y-a)/(b-a)
            if d<=u+(v-u)*t:
                return low+(high-low)*t


def at(y,offset=0.):
    import inlet
    return inlet.west(y)+inlet.WAY*.5+offset,y


def walks():
    # Locally X points to the east. d points towards the gym. A platform
    # is followed longitudinally, then the path turns at the stair itself.
    a,_,_,_,g,h=CROSS
    def rise(y):
        return [xy(d,y) for d in (1.185,2.316,3.43,4.22)]
    def top(y):return [xy(4.867,y),at(y)]
    yield "BankSouthSeats","西看台 · 南端入场、横梯至上沿",.969,[
        xy(-1.34,SOUTH+.98),xy(-.331,SOUTH+.884),xy(.397,SOUTH+.873),
        xy(.774,SOUTH+1.21),xy(.804,SOUTH+2.28),xy(.784,SOUTH+4.42),
        xy(.734,SOUTH+5.36),xy(.646,SOUTH+7.63),xy(.642,a-1.26),
        xy(.669,a-.539),xy(.764,a-.203),*rise(a),*top(a),at(a+1.4),at(a+5.21)]
    def stage(side):
        y=Y+side*POST
        y0=Y+side*(GAP-2.61)
        return [xy(-1.688,y0),xy(-.537,y0),
                xy(.156,y0),xy(.48,y0-side*.28),xy(.554,y0-side*1.11),
                xy(.54,y0-side*2.46),xy(.532,y0-side*3.88),
                xy(.413,y0-side*5.26),xy(.242,y+side*1.29),xy(.219,y+side*.538),
                xy(.298,y+side*.252),xy(.64,y+side*.048),
                *[xy(d,y) for d in (1.17,2.17,3.38,4.335,4.956)]]
    left,right=stage(-1),stage(1)
    u,v=Y-POST,Y+POST
    yield "BankPodium","主席台 · 南阶、侧廊与室内北出",.878,[
        *left,(-352.305,u+.23),(-352.493,u+.949),(-352.497,u+2.758),
        (-352.462,Y-3.297),(-352.238,Y),(-352.291,Y+3.16),
        (-352.335,v-2.61),(-352.317,v-.62),(-352.218,v+.72),
        (-352.431,v+1.347),(-352.996,v+1.647),(-353.973,v+1.793),
        (-355.277,v+1.817),(-356.043,v+2.113),at(221.9),at(223.),at(226.6)]
    yield "BankPodiumDown","主席台 · 从上沿经北阶下场",.876,[
        at(216.332),at(v-.842),at(v+.45),at(v+1.337,.278),(-354.311,v+1.711),
        (-353.164,v+1.631),(-352.472,v+1.375),(-352.147,v+.863),
        (-352.028,v+.291),*right[::-1]]
    yield "BankStandLoop","西看台 · 南北贯通的背面甬道",1.334,[
        at(y) for y in (181.395,186.,190.544,192.542,193.57,194.45,196.627,
                        197.837,198.918,202.,208.642,216.6,220.12,221.305,
                        222.606,225.644,227.954,229.413,234.121,242.06)]
    yield "BankNorthSeats","西看台 · 北端上看台再下至台前",.934,[
        xy(-1.075,NORTH-.745),xy(-.122,NORTH-.713),xy(.384,NORTH-.718),
        xy(.742,NORTH-1.09),xy(.803,NORTH-2.05),xy(.762,NORTH-4.76),
        xy(.663,NORTH-6.94),xy(.571,h+1.073),xy(.643,h+.43),
        xy(.822,h+.1),*rise(h),xy(4.645,h),at(h,-.033),at(h-1.891),
        at(g+1.774),at(g+.815),at(g+.277,.128),xy(4.714,g+.011),
        *rise(g)[::-1],xy(.721,g-.058),xy(.603,g-.46),xy(.593,g-1.73),xy(.578,g-4.717)]


PANELS=strips()
