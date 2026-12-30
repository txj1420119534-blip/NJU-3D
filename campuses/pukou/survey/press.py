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
