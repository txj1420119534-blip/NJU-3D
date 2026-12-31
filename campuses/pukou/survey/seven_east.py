"""Rear doorway, high apron and approach of the former seventh canteen.

T follows the actual skew of the long wall, starting at its eastern toe.
D is outward, into the yard. U west, V north as in seven.py.
"""
from math import sin,cos
import seven as b
import seven_back as r

C=cos(r.SKEW)
S=sin(r.SKEW)
START=(float(b.SETBACK[0]),float(b.SETBACK[2]))
END=(26.623,68.871)
# Nominal projection of the wall. The near glass is 110 mm behind this
# face. Set to zero to evaluate the simpler straight wall alternative.
BAY=.627
PAIR=(1.50909,2.1454,1.62626,9.15323,11.73256)
RETURN=(7.179,9.361)
VENT=(7.79,8.487,9.181,11.556)
DOOR=(9.487,11.363,10.812)
COVERED=((14.198,15.817),(16.459,18.024),(18.644,20.269),
         (20.872,22.493),(25.144,26.794))


def uv(t,d=0.):
    return START[0]+C*t-S*d,START[1]+S*t+C*d


def world(t,d=0.):
    return b.world(*uv(t,d))


def local(u,v):
    x,y=u-START[0],v-START[1]
    return C*x+S*y,C*y-S*x
