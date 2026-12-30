"""Northern return to Lanshan Road. Provisional visible limits, not a parcel.

X east and Y north in the avenue frame, before rotation. The wall in the
school tour and the gate symbol in the 2024 guide take precedence here.
Keep the source polygon intact in frame.shapes() for future registration.
"""
from math import hypot,cos,sin

# Limit the replacement to the northeast. The old segment crosses both
# the pitch surround and a stand. Keep the original west tie and end.
LIP=(-208.543,348.728)
HALF=3.787
SIDE=[(-194.448,236.716),(-202.335,258.042),(-206.87,278.113),
      (-208.131,296.448),(-208.275,321.134),
      (LIP[0],LIP[1]-HALF),(LIP[0],LIP[1]+HALF),
      (-209.732,375.34),(-211.328,394.37),(-214.87,416.77),
      (-219.67,439.97),(-222.33,447.6),(-225.29,450.09),
      (-229.3,450.384),(-250.,447.08),(-279.,441.71),
      (-315.836,429.184),(-352.48,415.665),(-375.314,407.434)]
START=(-193.,212.)
FINISH=(-515.,364.)
# The west tie joins the long straight precisely, at Xishan Road.
JUNCTION=(-363.316,329.-18.316*70./205.)
TURN=(-345.,329.)
LANE=[TURN,(-332.573,333.084),(-321.81,335.666),(-307.844,338.942),
      (-288.695,342.31),(-266.5,344.932),(-242.358,347.102),
      (-222.34,348.132),LIP,(-201.5,348.895)]
WIDTH=6.176
WALK=[(-364.11,289.446),(-363.786,305.174),JUNCTION]


def perimeter(shape):
    from shapely import Polygon
    xy=list(shape.exterior.coords)
    def anchor(t):
        i=min(range(len(xy)),key=lambda j:hypot(xy[j][0]-t[0],xy[j][1]-t[1]))
        if hypot(xy[i][0]-t[0],xy[i][1]-t[1])>1.:raise ValueError("New boundary survey")
        return i
    i,j=anchor(START),anchor(FINISH)
    if not i<j:raise ValueError("Boundary orientation")
    result=Polygon(xy[:i+1]+SIDE+xy[j:])
    if not result.is_valid:raise ValueError("Invalid northern outline")
    return result


def north_segment(a,b):
    return tuple(a) in SIDE or tuple(b) in SIDE


def grade(s):
    import numpy as np
    def ramp(x):
        t=np.clip(x,0.,1.)
        return t*t*(3.-2.*t)
    # Keep a level departure past the east wall of the gymnasium.
    # At the last junction Xishan Rd and Jinling Ave share a datum.
    x,y,z=s.xx,s.yy,s.zz
    k=(x>=-420.)&(x<=-167.)&(y>=263.)&(y<=389.)
    a,b=x[k],y[k]
    side=ramp((a+392.)/20.)*ramp((-a-348.)/7.)
    w=side*ramp((b-273.)/15.)*ramp((344.-b)/14.)
    zen=3.351-.891*ramp((b-284.)/42.)
    z[k]+=w*(zen-z[k])
    # The roadway stays above the retaining slope, tapering slowly up
    # to the municipal lane. Preserve the measured level of the track.
    v=np.interp(a,[-392.,*np.asarray(LANE)[:,0]],[312.95,*np.asarray(LANE)[:,1]])
    w=ramp((a+390.)/22.)*ramp((-a-182.)/21.)*ramp((27.-abs(b-v))/15.)
    w[(a>=-344.)&(a<=-216.)&(b<=320.)]=0.
    h=2.448+.859*ramp((a+350.)/148.)
    z[k]+=w*(h-z[k])


def walks():
    yield "BankNorth","西山路向北转金陵大道至北门内侧",1.428,[
        (-364.654,271.325),(-364.421,278.406),*WALK[:-1],(-363.492,316.227),
        (-363.253,319.14),(-362.56,321.17),(-361.07,322.759),(-358.09,324.252),
        (-352.11,326.386),*LANE[:-2],(-214.67,348.582)]
    yield "BankLane","北门向西回望高分子工程材料研究中心",1.481,[
        (-206.708,348.54),*LANE[-3::-1],(-352.546,326.374),(-361.242,323.838)]


def gaze(k,x,y,z,a,b,s,blend):
    turn=0.
    if k=="BankNorth":
        turn=.571*blend(s,14.,18.)*blend(s,31.,27.)
        turn-=.509*blend(s,77.,82.)*blend(s,97.,92.)
    else:turn=.604*blend(s,60.,66.)*blend(s,88.,83.)
    u,v=a-x,b-y
    return x+u*cos(turn)-v*sin(turn),y+u*sin(turn)+v*cos(turn),z-.124
