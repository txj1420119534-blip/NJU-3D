"""District II, 109. All dimensions are optical estimates, not seat plans.

A positive y points towards the audience and the SE corner of block A.
The direction is an interpretation of the two return windows, undercrofts
and the chamfer in the school's guide. Keep yaw and fit-out independent.
"""
from math import sin, cos, degrees, pi
import plaza

U,V=30.14,-46.1
FLOOR=plaza.LANE
ANGLE=plaza.ANGLE+3*pi/4
C,S=cos(ANGLE),sin(ANGLE)
X,Y,Z=plaza.world(U,V,FLOOR)
# Local measured features in the chamber frame.
FRAME=(.17527,-3.277935,1.170789,-7.495467,2.013483,.41499)
EXTENT=14.48067
REAR=10.111
SIDE=8.825
RETURN=EXTENT-REAR
SHOULDER=EXTENT-SIDE
DOOR=-5.823
WIDTH=1.455
STAGE=-4.7876
DECK=.3465
SCREEN=-8.9021
BACK=-9.407
DESK=-1.8406
TREAD=.28769
RISE=.159697
FLIGHT=26
TOP=RISE*FLIGHT
STEP_Y=-3.53596
AISLE=8.188
GALLERY=8.5794
CEILING=7.277
OUTLINE=[(-SIDE,-6.868),(-4.237,BACK),(4.237,BACK),(SIDE,-6.868),
         (SIDE,SHOULDER),(RETURN,REAR),(-RETURN,REAR),(-SIDE,SHOULDER)]


def world(x,y,h=0.):
    return X+C*x-S*y,Y+S*x+C*y,Z+h


def local(x,y):
    return C*(x-X)+S*(y-Y),C*(y-Y)-S*(x-X)


def uv(x,y):
    return plaza.local(*world(x,y)[:2])


def camera():
    a,b,h,yaw,pitch,roll=FRAME
    x,y,z=world(a,b,h)
    return x,-y,z,yaw-degrees(ANGLE),pitch,roll


def legacy():
    # Reference only. P39 D3 uses this eye in the old provisional room.
    a,b,h,yaw,pitch,roll=FRAME
    return a-160.,217.-b,h-3.4,yaw,pitch,roll
