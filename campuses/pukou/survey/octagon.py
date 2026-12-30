"""Teaching block III, rooms 117–120. Local u north, v west, heights from
the plaza datum. Fitted to 2-07 and 1-24, with uncertain outer elevations.
See notes/octagon.md and the two survey programmes for controls.
"""
import plaza as s

KEY="octagon"
U,V=55.060468,63.268973
M=3.607550
SOUTH,NORTH=33.821,79.624
FLOOR=s.GROUND
UPPER=FLOOR+3.946
SOFFIT=FLOOR+2.753
HIGH=FLOOR+7.2565
ROOF=6.4
TOP=FLOOR+9.3835
RAIL=FLOOR+5.0334
AIR=(-164.46689,195.911921,63.188886,-5.107207,.27864,.268747)
EYE=s.campus((U-.04949,-V+.033435,FLOOR+1.379391,-95.191609,1.597218,-3.113637))

# Relative u and v of the north-west roof, in multiples of M. Rotate
# to obtain each of the four classrooms. The centre is a light well.
CELL=((2,1),(3,2),(3,3),(2,4),(1,4),(0,3),(-1,3),(-1,2),(0,1),(1,0))


def world(u,v,h=None):
    return s.world(U+u,V+v,h)


def local(x,y):
    u,v=s.local(x,y)
    return u-U,v-V
