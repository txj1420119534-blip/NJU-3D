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

# Poles with visible foot plates. Only the east end is legible enough
# to show a sample strung volleyball net. This setup is reversible.
STRUNG=(7,)
GATES=[x+(-1 if i in (1,3,5) else 1)*6.816 for i,x in enumerate(TENNIS)]
OPEN=2.188
DIVIDE=[VWEST+.147,*[(PADS[i]+PADS[i+1])*.5 for i in (2,4,6)],VEAST-.143]
BASE=SOUTH+.159
ROW=BACK+.164


def junction(v):
    # The west edge of the sloping service road in this survey frame.
    left=a.WEST-a.WK
    u=U+VEAST*cos(radians(TURN))-v*sin(radians(TURN))
    end=VEAST+(left-u)/cos(radians(TURN))
    t=V+end*sin(radians(TURN))+v*cos(radians(TURN))
    z=a.RANGES[0][2]
    return end,t,z+(a.YARD-z)*(t-a.FOOT)/(a.CROSS-a.FOOT)


def config():
    return dict(frame=[X,Y,ANGLE],slab=[WEST,EAST,NORTH,VWEST,VEAST,SOUTH,APR,LEVEL],
                apron=[junction(y) for y in (APR,0.)])


def top(u,v):
    if WEST<=u<=EAST and 0.<=v<=NORTH:return LEVEL
    if VWEST<=u<=VEAST and SOUTH<=v<=APR:return LEVEL
    if u<WEST or not APR<=v<=0.:return
    if u<=VEAST:return LEVEL
    x0,_,z0=junction(APR)
    x1,_,z1=junction(0.)
    t=1.-v/APR
    if u>x0+t*(x1-x0):return
    a1=(u-VEAST)/(x1-VEAST)
    b0=max(0.,(u-VEAST-t*(x1-VEAST))/(x0-VEAST))
    return LEVEL+(z1-LEVEL)*min(a1,t)+(z0-LEVEL)*b0


def walks():
    m=MID
    yield "BankNetLane","西路转入两排球场之间",1.513,[world(u,v) for u,v in [
        (51.82,-33.617),(51.74,-21.4),(51.681,-10.557),(51.526,-5.123),
        (51.334,-3.62),(50.69,-2.51),(49.72,-1.994),(47.56,m),
        (42.,m),(28.,m),(12.,m),(-4.,m),(-19.,m),(-31.,m),
        (-43.,m),(-58.,m),(-72.,m)]]
    door=GATES[4]
    yield "BankRally","中门进入网球场，绕网柱看练习墙",1.277,[world(u,v) for u,v in [
        (28.143,m),(23.71,m),(19.112,m),(17.611,-1.602),
        (16.783,-.943),(door,.074),(door-.196,1.556),(15.128,2.522),
        (12.428,3.571),(10.22,5.099),(10.319,7.632),(12.823,9.774),
        (15.67,11.506),(16.924,14.057),(17.514,17.661),(17.51,20.744),
        (17.445,24.068),(16.023,28.316),(13.439,30.818),(10.173,31.846),
        (6.326,31.912),(4.13,30.982),(2.312,27.999),(2.333,24.728),
        (2.124,22.542),(1.865,20.883),(1.575,18.663),(1.599,15.919)]]
    x=PADS[3]
    yield "BankVolleys","排球场穿行 · 两片之间折返",1.393,[world(x+u,v) for u,v in [
        (-7.8,m),(-4.78,m),(-1.84,-1.879),(-.477,-2.483),(.16,-3.72),
        (.18,-6.123),(.113,-11.57),(.667,-19.279),(1.372,-22.157),
        (3.139,-23.942),(6.997,-24.86),(11.2,-24.318),(13.833,-22.741),
        (14.618,-19.357),(14.224,-10.902),(14.187,-6.914),(14.01,-4.11),
        (14.235,-2.951),(15.037,-2.133),(16.157,m),(22.633,m)]]


def gaze(key,x,y,z,a0,b0,s,blend):
    u,v=local(x,y)
    if key=="BankNetLane":
        t=blend(v,-8.,-3.)*(-.828*blend(u,43.,31.)*blend(u,8.,17.)+
           .838*blend(u,1.,-11.)*blend(u,-34.,-23.)-.674*blend(u,-39.,-54.))
    elif key=="BankRally":
        t=.992*blend(s,20.,25.)*blend(s,39.,34.)-.559*blend(s,49.,59.)
    else:
        t=-.364*blend(s,4.,12.)*blend(s,23.,18.)-.281*blend(s,36.,45.)
    d,e=a0-x,b0-y
    return x+d*cos(t)-e*sin(t),y+d*sin(t)+e*cos(t),z-.192
