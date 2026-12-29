"""Editable local metres at the south-east corner of the sign wall.

The origin is on the pavement. +y points into the building. The small
azimuth is applied in the campus avenue frame before survey/frame.py.
Survey cameras follow the (east, south, up, heading, pitch, roll) convention.
Displayed digits preserve projections, not survey precision.
"""
from math import cos,sin,radians,pi

STREET=(-27.34840,31.38785,1.61046,3.17707,-1.47890,-.61346)
AIR=(8.62619,37.10532,26.58551,-5.31494,.19669,.43089)
DORM=(-153.13542,42.34622,71.82472,74.40778,1.32823,-.29757)
EAST,H,LINTEL,DEPTH=13.49622,24.39300,17.65277,62.30343
NAME,FIRST,PITCH=6.64226,21.21635,3.01772
OFFSET,GAP,FRONT,R,FIN,FY=5.79942,11.38533,2.81811,.90496,.87401,6.22741
LIP,STEP,LOW,TOP,BEND,RADIUS=.53582,2.27493,18.68008,21.89869,59.61123,33.56998
FOOT,GO,RISE,PAUSE1,PAUSE2=-1.82674,.38167,.151756,1.60233,1.94055
X,Y,Z,AZ,WIDTH=-136.24870,-8.56459,-.82372,-.13727,109.82697
VALUES=(*STREET,*AIR,EAST,H,LINTEL,DEPTH,NAME,FIRST,PITCH,OFFSET,GAP,FRONT,R,FIN,FY,
        LIP,STEP,LOW,TOP,BEND,RADIUS,FOOT,GO,RISE,PAUSE1,PAUSE2,X,Y,Z,AZ,WIDTH,*DORM)

ANGLE=radians(AZ)
C,S=cos(ANGLE),sin(ANGLE)
POSTS=tuple(-EAST-OFFSET-i*GAP for i in range(3))
END=BEND+pi*RADIUS/2
SLOTS=tuple(LIP+i*STEP for i in range(48))
FLIGHTS=((FOOT,0,15),(FOOT+GO*15+PAUSE1,15,10),
         (FOOT+GO*25+PAUSE1+PAUSE2,25,10))
LEVEL=35*RISE
LAND=FLIGHTS[-1][0]+10*GO


def world(x,y,z=None):
    xy=(X+C*x-S*y,Y+S*x+C*y)
    return xy if z is None else (*xy,Z+z)


def local(x,y):
    return (x-X)*C+(y-Y)*S,(y-Y)*C-(x-X)*S


def campus(camera):
    x,s,z,h,p,r=camera
    u,v,w=world(x,-s,z)
    return u,-v,w,h-AZ,p,r


def facade(length,inset=0.):
    """Arc coordinate westward, intersecting the tangent at the spring."""
    a=max(0.,length-BEND)/RADIUS
    return (-EAST-min(length,BEND)-(RADIUS-inset)*sin(a),
            RADIUS-(RADIUS-inset)*cos(a))


def rise(y):
    """Smooth eye path through the tread midlines, including both landings."""
    h=0.
    for start,_,n in FLIGHTS:
        h+=max(0.,min(float(n),(y-start)/GO+.5))
    return h*RISE

# Lower reading room has a recessed arc from the portico onward.
# Fractional bay coordinates allow jambs and spandrels to share vertices.
TURN=(-43.118,4.574,-24.731,1.475,-3.426,16.092,10.514,2.397)
BAYS=32


def reading(j,inset=0.,shape=TURN):
    start,pitch,k,bias,taper,_,cubic,quad=shape
    f=j/31.
    t=radians(start+j*pitch+k*f*f+cubic*f**3)
    r=RADIUS-bias-taper*f-quad*f*f-inset
    return -EAST-BEND-r*sin(t),RADIUS-r*cos(t)

# Provisional cross-section beyond the last visible riser.
LEFT=-47.68
DOOR=30.25
AISLE=(POSTS[0]+POSTS[1])*.5
CLEAR=3.46
FACADE=16.58
WING=18.12
TAIL=59.42
EDGE=(-61.47,-51.59,4.43)
META=(X,Y,Z,ANGLE,EAST,GO,RISE,FLIGHTS,DEPTH,LEFT,EDGE,FOOT,FY,DOOR)


def margin(y):
    x,u,v=EDGE
    if y<v:return x+(u-x)*max(0.,(y-FOOT)/(v-FOOT))
    if y<FY:return u+(LEFT-u)*(y-v)/(FY-v)
    return LEFT
