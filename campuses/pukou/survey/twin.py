"""Shuangtingyuan in local metres. Values rounded from twin_fit.py.

The local origin is on the street, positive y points into the court.
A positive local x goes towards the northwest. The ~135.95 degree
rotation is counterclockwise about Z relative to the campus frame.
"""
from math import sin,cos,radians

EYE=(-291.212785,129.796824,5.714595,-133.869839,.236719,1.344697)
X,Y,Z=-294.117586,-132.11997,4.206837
ANGLE=radians(135.949906)
C,S=cos(ANGLE),sin(ANGLE)
LOW=(.293334,0.,Z,5,7.685972,.329687,.159469)
PAD=Z+LOW[3]*LOW[-1]
HIGH=(0.,6.485514,PAD,12,7.814564,.241168,.134182)
DECK=PAD+HIGH[3]*HIGH[-1]
ENTRY,PITCH,POST=12.509077,3.710535,.438705
SOFFIT,SILL,LINTEL,CROWN=(DECK+h for h in (2.788603,4.535813,6.448703,8.164325))
INNER=(0.,14.334669,DECK,15,3.145608,.273855,.162773)
MID=DECK+INNER[3]*INNER[-1]
TURN_Y=INNER[1]+(INNER[3]-1)*INNER[-2]
TURN_X=INNER[4]*.5+.016782
RETURN=(8,.275272,.163492)
UPPER=MID+RETURN[0]*RETURN[-1]


def place(u,v):
    return X+C*u-S*v,Y+S*u+C*v


def local(x,y):
    a,b=x-X,y-Y
    return C*a+S*b,C*b-S*a
