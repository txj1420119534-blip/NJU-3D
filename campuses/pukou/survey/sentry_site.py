"""Local metres at the southeast eave of the office beside the courts.

This is a visible-envelope approximation, not an as-built site plan.
See sentry_fit.py for the image constraints, accuracy and weak heights.
"""
from math import cos,sin,radians

KEY="xishan"
SURVEY=(-475.8968111,163.6804716,.3497399,29.7212829,26.5342019,
        11.7304784,7.0252624,6.1122805,6.5650801,8.179653,
        10.1104442,9.7105557,4.172022)
X,Y,A,W,H,SHORT,SPAN,WEST,EAST,EAVE,RIDGE,LOW,FLOOR=SURVEY
YAW=radians(A)
C,S=cos(YAW),sin(YAW)
TAIL=H-SPAN
LEFT=WEST-W
KNOT=TAIL+.5*SPAN*(LOW-EAVE)/(RIDGE-EAVE)
# Window centres seen in the down face of 3-11. East elevation.
CENTRES=(1.64,5.84,9.65,13.89,17.76)
# Visible courtyard doors in the same tour's left face.
DOORS=(15.204,16.886)


def world(u,v,*z):
    return X+C*u-S*v,Y+S*u+C*v,*z


def local(x,y):
    return C*(x-X)+S*(y-Y),C*(y-Y)-S*(x-X)
