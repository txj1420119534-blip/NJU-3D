"""Jinling Avenue courts. No new building on the guide's dashed outline."""
from math import cos,sin,radians
import poly_site as a


# W4 front corner in the material centre axes, delta yaw, tennis pitch,
# depth to the net, opaque panel length, fourth volleyball reference
# on the north line, pitch, panel height and western court offset.
SURVEY=(-82.895746,24.655171,-.529337,19.473671,19.386814,19.533913,
        -115.545282,18.290561,13.997647,3.918787,3.122426)
U,V,TURN,BAY,NET,WALL,RED_U,RED_V,STEP,HEIGHT,WIDER=SURVEY
X,Y=a.world(U,V)
ANGLE=a.ANGLE+radians(TURN)
LEVEL=2.33
KEY="nets"


def world(u,v,*z):
    return (X+u*cos(ANGLE)-v*sin(ANGLE),Y+u*sin(ANGLE)+v*cos(ANGLE),*z)


def local(x,y):
    return (x-X)*cos(ANGLE)+(y-Y)*sin(ANGLE),(y-Y)*cos(ANGLE)-(x-X)*sin(ANGLE)


RED,LINE=local(*a.world(RED_U,RED_V))
VOLLEY=LINE-9.
TENNIS=[(i-3.5)*BAY-(WIDER if i==0 else 0.) for i in range(6)]
PADS=[RED+(i-3)*STEP for i in range(9)]
# The end runoffs are less well constrained than the two solid partitions.
FENCE=[(i-4)*BAY-(WIDER+.95 if i==0 else 0.)+(2.157 if i==6 else 0.)
       for i in range(7)]
WALLS=(FENCE[2],0.)
BACK=2*NET

# The gaps between play surfaces were estimated from 3-11 and 3-05.
# Local y=0 is the green fence. East ramp follows the service road.
WEST=FENCE[0]-.275
EAST=FENCE[-1]+.573
NORTH=BACK+.385
VWEST=PADS[0]-7.183
VEAST=PADS[-1]+6.922
SOUTH=VOLLEY-11.566
APR=LINE+3.252
MID=(APR-.153)*.5


def grade(s):
    # Flatten only the west tip of the pad, where native terrain begins
    # to climb into the southwest runoff. Leave the avenue surface alone.
    import numpy as np
    x,y,z=s.xx,s.yy,s.zz
    i=(x<-501.)&(x>-607.)&(y>246.)&(y<318.)
    u,v=local(x[i],y[i])
    def smooth(t):
        t=np.clip(t,0.,1.)
        return t*t*(3.-2.*t)
    weight=smooth((u+100)/8.)*smooth((-39-u)/9.)
    weight*=smooth((v+37.)/6.)*smooth((-8.-v)/8.)
    z[i]-=weight*np.maximum(0,z[i]-2.15)
