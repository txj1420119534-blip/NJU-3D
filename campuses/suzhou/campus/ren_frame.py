"""Local grid for the Ren residence court. Derived from the 260825 plan."""
from math import atan2

from geometry import rotate, wing

ANGLE = -atan2(178,284)
ORIGIN = (-36.54,230.96)


def east(x,y):
    a,b=rotate(x,y,ANGLE)
    return ORIGIN[0]+a,ORIGIN[1]+b


def site(x,y):
    return wing(*east(x,y))


# The cross-road canopy makes a dogleg before reaching Yuanhe.
CANOPY = tuple(east(*q) for q in ((45.26,-42.07),(45.26,-25.85),(37.34,-25.85),(37.34,-3.2)))
