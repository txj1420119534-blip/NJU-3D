"""Teaching block III, rooms 117–120. Local u north, v west, heights from
the plaza datum. Fitted to 2-07 and 1-24, with uncertain outer elevations.
See notes/octagon.md and notes/atrium.md for controls.
"""
from math import pi
import plaza as s

KEY="octagon"
U,V=55.060468,63.268973
M=3.607550
# Match the actual abutments of the two adjacent modelled wings.
SOUTH,NORTH=33.821,79.468
FLOOR=s.GROUND
SOFFIT=FLOOR+2.753
HIGH=FLOOR+7.2565
ROOF=6.4
TOP=FLOOR+9.3835
AIR=(-164.46689,195.911921,63.188886,-5.107207,.27864,.268747)
EYE=s.campus((U-.04949,-V+.033435,FLOOR+1.379391,-95.191609,1.597218,-3.113637))

# Relative u and v of the north-west roof, in multiples of M. Rotate
# to obtain each of the four classrooms. The centre is a light well.
CELL=((2,1),(3,2),(3,3),(2,4),(1,4),(0,3),(-1,3),(-1,2),(0,1),(1,0))
# The eaves and roof joints include part of the corridors. Preserve
# that lattice for image registration. Split the interiors separately.
ROOM=((1,4),(2,4),(3,3),(3,2),(2,1),(1,1),(0,2),(0,3))
ARM=((1,1),(3,1),(3,0),(2,0),(1,-1))
NUMBERS=(117,118,120,119)


def world(u,v,h=None):
    return s.world(U+u,V+v,h)


def local(x,y):
    u,v=s.local(x,y)
    return u-U,v-V


# Joint north staircase hypothesis from atrium_stair_fit, n=6.
# H subtracts FLOOR, in metres. The first 0.105 m is taken up in the
# short slope under the windows, not an extra concealed riser.
SOUTH_END=SOUTH-U
NORTH_END=NORTH-U
MOUTH=10.924
BASE=.105023
MIDDLE=BASE+9*.1654193
TURN=MIDDLE+13*.1461333
HEIGHT=TURN+6*.1391244
UPPER=FLOOR+HEIGHT
WELL=3.357734
CLIP=.156287
GUIDE=3.720452
RAIL=FLOOR+5.178055
WEST_FACE=3.414376
EAST_FACE=.179188
DIVIDE=1.785848
DROP=-.04821
SILL=DROP+5*.115376
# Relative u, v and local height. Store negative slopes in ascending
# coordinate order, so a complete walk can use the same rule in reverse.
STEPS=(
    s.Flight("south_link",0,-2.568,.347,-16.488-4*.28771,-16.488,5,SILL,DROP),
    s.Flight("full",0,EAST_FACE,WEST_FACE,11.894972,11.894972+8*.292322,9,BASE,MIDDLE),
    s.Flight("half",0,EAST_FACE,DIVIDE-.075,15.66493,15.66493+12*.273563,13,MIDDLE,TURN),
    s.Flight("upper",0,DIVIDE+.075,WEST_FACE,15.457429,15.457429+5*.256535,6,HEIGHT,TURN))
RAMP_START=8.9
JOINT=STEPS[1].lo-.5*STEPS[1].tread
GATE_START=STEPS[0].hi+.5*STEPS[0].tread
LINK=15.457429
STATION=s.campus((U+24.089803,-V-1.445782,FLOOR+5.415102,-86.757016,.351239,.078658))


def plate():
    return dict(origin=(*world(0.,0.,FLOOR),s.ANGLE),M=M,
                stairs=[list(g.patch()) for g in STEPS],
                bridge=(SOUTH_END,NORTH_END,MOUTH,RAMP_START,JOINT,DIVIDE,LINK,HEIGHT),
                opening=(WELL,CLIP,GUIDE),entry=(GATE_START,DROP,BASE))


def height(x,y,previous=None):
    # Relative levels under each bridge are distinct. Follow the previous
    # support only where both the upper and the lower gallery are possible.
    u,v=local(x,y)
    z=s.Z+FLOOR
    above=previous is not None and previous>z+TURN-.612
    east,first,second,last=STEPS
    if u>=LINK and v>DIVIDE:
        return z+last.height(u)
    if u>LINK and v<=DIVIDE:
        return z+second.height(u)
    if above:return z+HEIGHT
    if u< -MOUTH:
        if u<=GATE_START:return z+east.height(u)
        return z+DROP*(u+MOUTH)/(GATE_START+MOUTH)
    if u>=JOINT:
        if u<LINK:return z+first.height(u)
        return z+second.height(u)
    return z+BASE*max(0.,(u-RAMP_START)/(JOINT-RAMP_START))


def chamber(i,outline=ROOM):
    # Real dimensions in the local u,v system. Use CELL for roof panels.
    p=[(u*M,v*M) for u,v in outline]
    for j in range(i):p=[(v,-u) for u,v in p]
    return p


def at_angle(i):
    # In an arm, x points right when facing away from the central well,
    # y points towards the outer wall. Arms start at north and turn east.
    return -(i+1)*pi/2


def in_arm(i,x,y):
    u,v=y,-x
    for _ in range(i):u,v=v,-u
    return u,v

def walk():
    from math import sin,cos
    # A single continuous track from the south wing. Cross the same
    # points in the north corridor twice, with different floor heights.
    approach=[
        (-20.419,-1.271),(-18.986,-1.273),(-17.899,-1.289),
        (-16.271,-1.327),(-15.274,-1.46),(-13.117,-1.738),
        (-11.062,-1.818),(-9.849,-1.828),(-6.814,-1.647),
        (-4.016,-1.392),(-1.661,-.818),(-.127,-.194),
        (1.662,.59),(3.847,1.278),(6.528,1.492),(8.448,1.328),
        (10.513,1.091),(12.072,1.023),(13.994,.946),(14.963,.915),
        (15.821,.907),(17.902,.914),(19.297,.939),(19.907,.982),
        (20.351,1.173),(20.567,1.556),(20.589,1.977),(20.411,2.397),
        (20.023,2.597),(19.378,2.643),(17.796,2.642),
        (16.583,2.633),(15.233,2.628),(13.763,2.62),(11.119,2.609),
        (8.832,2.587),(7.482,2.431)]
    arc=[(4.317*cos(i/8),-4.317*sin(i/8)) for i in range(1,48)]
    turns=[(6.108,1.86),(5.139,1.278),(4.567,.639),(4.348,.113),
           *arc,(4.558,1.336),(5.148,1.327),(6.102,1.79)]
    # Turn on the south landing. End with a last unobstructed look
    # across the passage instead of walking straight up to the closed doors.
    back=[(-17.931,-1.471),(-18.594,-1.657),(-19.213,-1.697),
          (-19.614,-1.555),(-19.873,-1.24),(-19.883,-.874),
          (-19.691,-.572),(-19.361,-.424),(-18.651,-.427)]
    return [world(u,v) for u,v in [*approach,*turns,*reversed(approach[3:]),*back]]
