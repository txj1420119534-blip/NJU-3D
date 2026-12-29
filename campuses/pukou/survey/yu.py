"""Local metre controls for the Yuhui group, east of the teaching block.

X east and Y north relative to the same plaza baseline. The set-out of
the taller wings, the two yards and the park cameras is from yuhui_fit.
Use the frontal solution for the experimental building. Keep misclosure
on adjacent cube faces visible. No image-dependent camera corrections.
"""
import plaza as s
from math import radians

ANGLE=radians(s.AZ)
X,Y,Z=s.X,s.Y,s.Z
ROAD=(86.747736,.16645,-.709325,-89.414393,-1.537256,-1.158822)
SKY=(156.675791,1.453911,18.978582,4.302789,.632957,-.168021)
PARK=(150.589309,83.091968,23.692327,-3.952527,-.202421,-.127103)
LAB=(91.111967,-47.349598,-.385847,87.566429,-4.189699,.120024)
HILL=(184.085629,-202.445977,57.584543,-.454814,-.460655,.095254)

WEST,INNER,TOP=116.632914,11.201168,22.206308
BRIDGE,EDGE,SOUTH,OUTER,LOW=137.594037,-9.47237,141.458282,-25.751924,19.77886
RIM,ARCH,INSIDE,OUTSIDE=11.98316,2.180735,3.528076,7.910267
REAR,EAVE,BACK,END,ROOF=145.491709,14.320568,173.283757,186.715905,12.163185
ANCHOR,ELEV,CARPET,NE,SE,COVER=141.554795,14.427457,-1.90911,11.115469,-8.874195,.299815
LONG=193.534706

FACE,BOTTOM,ABOVE,BEAM,UPPER,CENTRE=126.997629,31.210414,62.476982,3.476378,13.29762,46.816139
START,GO,RISE,SPAN=122.069084,.316739,.13792,12.885572
NORTH,BLOCK,HIGH,TOWER,TOWER_TOP,GRADE=96.286694,124.12968,16.912101,28.504988,25.088434,-1.944168
MIDDLE=(INNER+EDGE)*.5


def world(x,y,z=None):
    return s.world(y,-x,z)


def local(x,y):
    u,v=s.local(x,y)
    return -v,u


def campus(camera):
    x,neg,z,h,p,r=camera
    i,j,k=world(x,-neg,z)
    return i,-j,k,h-s.AZ,p,r

# Grade profiles in the direction of the east axis. Use the observed
# nosings, without moving the tops of the steps to shorten the bridges.
from typing import NamedTuple


class Flight(NamedTuple):
    key: str
    start: float
    going: float
    count: int
    bottom: float
    rise: float
    left: float
    right: float

    @property
    def last(self):
        return self.start+(self.count-1)*self.going

    @property
    def top(self):
        return self.bottom+self.count*self.rise

    def curve(self):
        t=self.going*.5
        return self.start-t,self.last+t,self.bottom,self.top


LANE=-2.11
# Overlap the rotated avenue edge by at least 0.30 m. Its east face
# passes through x = 11.255 in campus coordinates, not in this frame.
ROAD_END=95.344
PAD=CARPET+COVER
LAWN=PAD-.426
FRONT=Flight("front",135.388,.365,2,CARPET,COVER/2,MIDDLE-6.014,MIDDLE+6.014)
DOWN=Flight("lawn",147.024,.316,3,PAD,-.142,MIDDLE-3.19,MIDDLE+3.19)
UP=Flight("east",171.473,.318,3,LAWN,.142,MIDDLE-3.19,MIDDLE+3.19)
LABS=Flight("lab",START,GO,15,GRADE,RISE,CENTRE-SPAN,CENTRE+SPAN)
FLIGHTS=(FRONT,DOWN,UP,LABS)
LANDING=LABS.top
GLASS=FACE+1.114
JOIN=WEST+1.124
BORDER=13.31
MAIN_BACK=INNER+17.59
GARDEN=FACE+11.82


def rect(l,r,a,b,lo,hi=None):
    return l,r,a,b,l,r,lo,lo if hi is None else hi


def patches():
    out=[
        rect(ROAD_END,WEST,EDGE,INNER,LANE,CARPET),
        rect(WEST,BRIDGE,EDGE,TOWER,CARPET),
        rect(BRIDGE,REAR,EDGE,INNER,PAD),
        rect(REAR,BACK,EDGE,INNER,LAWN),
        rect(BACK,END,EDGE,INNER,PAD),
        rect(ROAD_END,JOIN,BOTTOM,ABOVE,LANE,GRADE),
        rect(JOIN,FACE+1.26,BOTTOM,ABOVE,GRADE),
        rect(LABS.last,GLASS+.11,LABS.left,LABS.right,LANDING),
        rect(FRONT.last,BRIDGE,FRONT.left,FRONT.right,PAD),
        rect(REAR,DOWN.start,DOWN.left,DOWN.right,PAD),
        rect(UP.last,BACK,UP.left,UP.right,PAD),
    ]
    for flight in FLIGHTS:
        l,r,h0,h1=flight.curve()
        out.append((l,r,flight.left,flight.right,l,r,h0,h1))
    return out


META=[X,Y,Z,ANGLE,patches()]


def height(x,y):
    u,v=local(x,y)
    for l,r,b,t,q,d,h1,h2 in reversed(META[-1]):
        if l<=u<=r and b<=v<=t:
            return Z+h1+(h2-h1)*max(0.,min(1.,(u-q)/(d-q)))
    return None
