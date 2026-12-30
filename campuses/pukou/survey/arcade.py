"""West shops. Local +u down the flight, local +v towards the lane."""
from math import cos,sin,radians
import laneway as l

X,Y=-353.032456,-132.650646
A=radians(16.702384)
C,S=cos(A),sin(A)
WIDTH=1.392718
STEP,RISE,N,GROUND=.310784,.151006,13,5.52921
END=(N-1)*STEP
FLOOR=GROUND+N*RISE
E=WIDTH*.5


def at(u,v):
    return X+C*u-S*v,Y+S*u+C*v


def local(x,y):
    return C*(x-X)+S*(y-Y),C*(y-Y)-S*(x-X)


def flight(u):
    if u>END:return GROUND
    if u<0.:return FLOOR
    return FLOOR-(1+min(N-2,int(u/STEP)))*RISE


# The east and south boundaries under the shop fronts are approximate.
# Return the vertices, not a GIS object, for the offline viewer.
def deck():
    return [at(.0,E),at(.0,-E),at(END,-E),(-344.148,-130.913),
            (-344.112,-142.756),(-343.986,-144.883),(-355.024,-145.396),
            (-358.784,-144.811),l.shop(15.512,6.077),l.shop(19.33,6.077),
            l.shop(19.33,.108),(-356.182,-133.824),(-355.81,-132.589)]


def guide():
    return dict(x=X,y=Y,angle=A,width=WIDTH,step=STEP,rise=RISE,risers=N,
                ground=GROUND,deck=deck(),floor=FLOOR,
                note="13 including the weak last band. 12 also possible.")
