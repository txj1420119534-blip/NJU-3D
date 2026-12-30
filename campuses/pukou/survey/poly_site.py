"""The two rooflines north of Jinling Avenue. All dimensions are estimates.

Before frame.grid, in the avenue axes. Red eave endpoints define v=0.
The materials centre name follows the guide, not the unnamed rear wing.
"""
from math import cos,sin,radians


SURVEY=(-382.952472,337.069046,19.278739,10.951327,14.355613,23.555595,
        13.313422,7.606452,1.035544,-2.116114,18.505980,6.418448,
        3.479617,3.459404,10.441855,14.249920,-.796594,35.138411,
        44.692287,25.724055,10.250355,1.009213)
(X,Y,YAW,H,R,W,I,C,D,F,T,L,J,B,K,E,U,V,WIDTH,LENGTH,M,TURN)=SURVEY
ANGLE=radians(YAW)
HALL=ANGLE+radians(TURN)


def world(u,v,*z):
    return (X+u*cos(ANGLE)-v*sin(ANGLE),Y+u*sin(ANGLE)+v*cos(ANGLE),*z)


def rear(u,v,*z):
    x,y=world(U,V)
    return (x+u*cos(HALL)-v*sin(HALL),y+u*sin(HALL)+v*cos(HALL),*z)


def eave():
    return [(-W,0.),(-I,0.),(-I,D),(-C,D),(-C,F),
            (C,F),(C,D),(I,D),(I,0.),(W,0.)]


def curb():
    return [(-T,L),(-J,L),(-J,B),(J,B),(J,L),(T,L),(T,K),(-T,K)]

# Entrance is obscured at ground level. Provisional steps and threshold.
LANDING=-2.314
GO=.354
RISE=.148
TOE=LANDING-2*GO
THRESHOLD=2.949
PAD=THRESHOLD-3*RISE
