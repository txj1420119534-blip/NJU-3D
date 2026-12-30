"""Northeast planted bank. R is measured from the north arc centre."""
from math import cos,sin

import fields as f

# Shared radial arrangement. Z values referenced to the green apron.
DATUM=72.385
CONTROLS=(.96377,.10811,.03282,76.28673,1.40800,.03281,78.28981,
          74.25841,72.63266,3.6295,.37624)
HUB=11.468
HUB_RADIUS=.87
TIER=.86
RISER=.399
ROWS=7
BACK=f.RIM+TIER*ROWS


def anchors(p=CONTROLS):
    """Ten centres then the shield's two upper corners, haunches and foot."""
    t,g,d,r,m,h,b,u,v,z,k=p
    return [(t+i*g+j*d,r-y*m) for i in [1,-1] for y in [0,1]
            for j in ((1,0,-1) if y==0 else (.5,-.5))]+[
            (t+h,b),(t-h,b),(t+h,u),(t-h,u),(t,v)]


def level(r,p=CONTROLS):
    return p[9]+(r-DATUM)*p[10]


def local(a,r,z):
    return r*cos(a),f.SPAN+r*sin(a),z


def world(p=CONTROLS):
    out=[]
    for a,r in anchors(p):
        x,y,z=local(a,r,level(r,p))
        out.append((*f.oval(x,y),z+f.Z))
    return out
