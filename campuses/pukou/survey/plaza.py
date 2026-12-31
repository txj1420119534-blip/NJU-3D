"""Teaching district controls. Measured with platform_fit, court_fit, platform_site.

Local u north and v west. The zero is the shadow line of the outer face
at the upper plaza elevation. Stage coordinates along the avenue, not UTM.
Camera second argument measures east (minus local v) for the shared solver.
"""
from math import sin,cos,radians

X,Y,Z,AZ=-85.466618,-266.849917,-1.354289,-.995076
SCALE=.9681609
ANGLE=radians(90.+AZ)
C,S=cos(ANGLE),sin(ANGLE)


def metres(*values):
    return tuple(t*SCALE for t in values)


EYE=(*metres(-.00963,33.177641,1.440264),.984705,-.868183,-.132998)
AIR=(*metres(-.048424,33.866700,25.141087),-5.481322,-.039720,.121583)
AXIS=(*metres(-4.239926,91.188323,19.604437),-.532149,1.368207,.348094)
YARD=(*metres(-.056282,-20.733898,2.819135),-2.014422,-.833781,.309197)
PITCH,END,POST,GAP,LOW,HIGH,BEAM,H=metres(7.291826,17.274967,.940887,5.866784,
                                         5.007948,7.187170,9.00656,14.533802)
TOE,GO,RISE,HALF,TILE,FIRST=metres(-11.457644,.299287,.150606,7.247561,2.048242,.186625)
U,M,L,B,DZ,EDGE=metres(31.171978,32.861667,44.248537,46.715524,.145231,7.307384)
INSIDE,REAR,CENTER,REAR_H,LAWN,BRONZE,BASE,DAIS=metres(18.393542,66.668945,12.167015,
                                         14.978271,1.168328,7.135876,39.995852,4.105378)
LIP,CEILING,OFFSET,PIER,BRIDGE,RAIL,CAP=metres(13.728452,5.243754,4.018958,.64212,
                                              5.446329,4.902571,7.266334)
WINDOW,SPAN,HEAD,SILL,SOUTH,NORTH=metres(6.067482,7.609057,4.945168,2.895501,17.573173,17.64503)
DECK=15*RISE
GROUND=-15*DZ
MID=-6*DZ
LEVELS=(GROUND,MID,0.,DECK,LAWN)


def world(u,v,z=None):
    xy=(X+C*u-S*v,Y+S*u+C*v)
    return xy if z is None else (*xy,Z+z)


def local(x,y):
    return (x-X)*C+(y-Y)*S,(y-Y)*C-(x-X)*S


def campus(camera):
    u,s,h,hdg,p,r=camera
    x,y,z=world(u,-s,h)
    return x,-y,z,hdg-90.-AZ,p,r

# Modelled breaks are measured at the nose. q-lo is the eastern/southern
# end. Width bounds are on the perpendicular coordinate. Monotone patches
# are also sent to the viewer, so it follows the same graded profiles.
from typing import NamedTuple

INNER=3*OFFSET
FAR=REAR+12.14
WALL=34.31
SIDE=EDGE+.287
DOCK=-32.028
NORTH_WALL=19.415
# Landing at the recessed door. Side road profile between the two flights
# remains an estimate. Do not propagate this z offset to the main axis.
LANE=-1.338
A_SILL=-.414
RIGHT=DECK-.628
RAMP=19.38
INNER_EDGE=INNER+.352
UPPER=TOE-U
CENTRE=TOE-M
EAST=TOE-L
LOWER=TOE-B
BAND=-12.32
SOUTH_TOE=BAND-1.68
PLANT=(-36.706,-22.615)
# 1 left and 1-11 down. The lowest flight runs farther south than
# the pair above it. The flagstone apron steps back around a grass bank.
SOUTH_FLIGHT=-9.797
ELBOW=-10.106
NOTCH=-15.151
NOTCH_E=-49.466
FLAG_E=-51.817
HATCH_END=-72.724
RETURN=-29.15


class Flight(NamedTuple):
    key:str
    axis:int
    left:float
    right:float
    lo:float
    hi:float
    n:int
    z1:float
    z2:float

    @property
    def tread(self):return (self.hi-self.lo)/(self.n-1)

    @property
    def rise(self):return (self.z2-self.z1)/self.n

    def bounds(self):
        limits=(self.left,self.right,self.lo,self.hi)
        return limits if self.axis else limits[2:]+limits[:2]

    def height(self,t):
        return self.z1+self.rise*max(0.,min(self.n,(t-self.lo)/self.tread+.5))

    def patch(self):
        a,b=self.lo-.5*self.tread,self.hi+.5*self.tread
        uv=(self.left,self.right,a,b)
        if not self.axis:uv=uv[2:]+uv[:2]
        return (*uv,self.axis,a,b,self.z1,self.z2)


BOTTOM=Flight("road",1,SOUTH_FLIGHT,EDGE,LOWER,EAST,9,GROUND,MID)
MIDDLE=Flight("grid",1,SOUTH_TOE,EDGE,CENTRE,UPPER,6,MID,0.)
MAIN=Flight("entrance",1,-HALF,HALF,TOE,TOE+14*GO,15,0.,DECK)
SIDEWAY=Flight("block_a",0,DOCK-3.41,DOCK+3.41,SIDE,SIDE+14*.307,15,0.,GROUND)
DOOR=Flight("a_lobby",0,DOCK-2.87,DOCK+2.87,NORTH_WALL+1.13,NORTH_WALL+2.705,6,LANE,A_SILL)
# The landing behind the photograph's glazed doors is inferred. Retain a
# matched descent in the model until the inside datum can be surveyed.
FOYER=Flight("a_inner",0,DOCK-2.87,DOCK+2.87,24.843,26.418,6,A_SILL,LANE)
SOUTH_GARDEN=Flight("gardens",0,UPPER,PLANT[0],SOUTH_TOE,BAND,6,MID,0.)
NORTH_GARDEN=Flight("beds",0,PLANT[1],TOE,SOUTH_TOE,BAND,6,MID,0.)
EXITS=tuple(Flight(k,1,*sorted([sign*INNER_EDGE,sign*INSIDE]),
                   LIP+.045,LIP+1.086,4,DECK,RIGHT)
            for sign,k in [(-1,"south_return"),(1,"north_return")])
# Short dark rise visible in historical 198-2 at C. Riser count,
# B correspondence, and the inner garden datum remain assumptions.
GARDEN=LANE+.588
ARCHES=tuple(Flight(k,1,l,r,-50.118,-49.152,4,LANE,GARDEN)
             for k,l,r in [("block_b",42.556,47.441),("block_c",69.53,75.277)])
PASSAGE_LAMPS=(54.783,52.151,48.387,44.284,39.93,36.7)
# Two provisional approaches below the gallery. The camera in 1-11
# shows paving on the inside but foliage conceals the difference in level.
BACK_STEPS=tuple(Flight(k,1,l,r,-8.957,-7.991,4,GARDEN,LANE)
                 for k,l,r in [("gallery_south",35.653,39.726),
                                ("gallery_north",63.783,67.619)])
# Southern tunnel shows a raised sill in 1-02. Four equal rises
# are a hypothesis. Keep the northern tunnel open at the lawn level.
YARD_DECK=LAWN+.015
UNDERPASS=Flight("west_portal",1,-INSIDE,-CENTER,REAR+.174,REAR+1.128,4,
                 YARD_DECK,YARD_DECK+.642)
FLIGHTS=(BOTTOM,MIDDLE,MAIN,SIDEWAY,DOOR,FOYER,SOUTH_GARDEN,NORTH_GARDEN,
         *EXITS,*ARCHES,*BACK_STEPS,UNDERPASS)
GALLERY_EDGE=BACK_STEPS[0].lo-BACK_STEPS[0].tread
RAMP_END=10.196

# Graded join to Central Avenue. 1-11_r controls the two hedge lines.
# Keep the paved apron at grade until the road overlap. No longitudinal
# survey is available for the internal service lane.
EAVE=56.82
END_BANK=70.912
PATH_EDGE=73.386
END_BLOCK=42.293
NORTH_END=90.176
NORTH_TOE=98.54
NORTH_BOUND=34.
NORTH_LIFT=.117
SPLAY=(33.821,END_BLOCK,28.731,37.71,GARDEN)
BANK=(SIDEWAY.hi,NORTH_WALL,NORTH_END,EAVE,END_BANK,PATH_EDGE,GROUND,LANE,
      NORTH_TOE,NORTH_BOUND,NORTH_LIFT,*SPLAY)


def bank(u,e):
    t=min(1.,max(0.,(u-SIDEWAY.hi)/(NORTH_WALL-SIDEWAY.hi)))
    n=min(1.,max(0.,(u-NORTH_END)/(NORTH_TOE-NORTH_END)))
    z=GROUND+(LANE-GROUND)*t*min(1.,max(0.,(END_BANK-e)/(END_BANK-EAVE)))
    toe=GROUND+NORTH_LIFT*min(1.,max(0.,(e-NORTH_BOUND)/(EAVE-NORTH_BOUND)))
    return z+(toe-z)*n


def patches():
    def flat(u,t,v,w,z):return (u,t,v,w,1,v,w,z,z)
    # Outer lower promenade wraps around the south edge of the upper one.
    out=[flat(SOUTH_FLIGHT,EDGE,HATCH_END,LOWER,GROUND),
         flat(ELBOW,EDGE,EAST,UPPER,MID),
         flat(NOTCH,ELBOW,NOTCH_E,UPPER,MID),
         flat(RETURN,NOTCH,FLAG_E,UPPER,MID),
         flat(RETURN,BAND,UPPER,TOE,MID),
         flat(BAND,EDGE,UPPER,TOE,0.),
         flat(-HALF,HALF,TOE,0.,DECK),
         flat(-INSIDE,INSIDE,0.,LIP+.051,DECK),
         flat(-INSIDE,INSIDE,LIP+.051,FAR+.286,LAWN),
         flat(CENTER,INSIDE,REAR,FAR+.286,YARD_DECK),
         flat(-INSIDE,-CENTER,REAR,UNDERPASS.lo,YARD_DECK),
         flat(-INSIDE,-CENTER,UNDERPASS.hi,FAR+.286,UNDERPASS.z2),
         flat(EDGE,SIDE,DOCK-3.41,DOCK+3.41,0.),
         (SIDEWAY.hi,NORTH_WALL,-EAVE,0.,0,SIDEWAY.hi,NORTH_WALL,GROUND,LANE),
         flat(NORTH_WALL,DOOR.lo,DOCK-3.11,DOCK+3.11,LANE),
         flat(NORTH_WALL,33.821,-EAVE,-28.731,LANE),
         flat(33.821,END_BLOCK,-EAVE,-40.384,LANE),
         flat(END_BLOCK,NORTH_END,-EAVE,-NORTH_BOUND,LANE),
         flat(33.821,69.08,BACK_STEPS[0].hi,3.011,LANE),
         (33.821,69.08,3.011,RAMP_END,1,3.011,RAMP_END,LANE,GROUND),
         flat(END_BLOCK,76.38,ARCHES[0].hi,BACK_STEPS[0].lo,GARDEN),
         flat(33.821,END_BLOCK,-28.731,BACK_STEPS[0].lo,GARDEN),
         flat(DOOR.hi,FOYER.lo,DOOR.left,DOOR.right,A_SILL)]
    for a in EXITS:out.append((a.left,a.right,a.hi,RAMP,1,a.hi,RAMP,RIGHT,LAWN))
    return out+[a.patch() for a in FLIGHTS]


PATCHES=patches()
META=(X,Y,Z,ANGLE,PATCHES)


def level(u,v):
    a,b,l,r,h=SPLAY
    if a<=u<=b and l<=-v<=l+(r-l)*(u-a)/(b-a):return h
    if SIDEWAY.hi<=u<=NORTH_TOE and -PATH_EDGE<=v<=-EAVE:return bank(u,-v)
    if NORTH_END<=u<=NORTH_TOE and -EAVE<=v<=-NORTH_BOUND:return bank(u,-v)
    for l,r,b,t,axis,x1,x2,h,k in reversed(PATCHES):
        if l<=u<=r and b<=v<=t:
            return h+(k-h)*max(0.,min(1.,((v if axis else u)-x1)/(x2-x1)))


def height(x,y):
    h=level(*local(x,y))
    if h is not None:return Z+h
