"""Working field coordinates in the avenue frame, metres, degrees.

The avatar and exported geometry share this site. See oval_fit for the
400 m constraint, west sprint extension and limited elevation evidence.
"""
from math import radians,sin,cos,hypot,pi,sqrt

MUSIC=(-291.5412,-124.3362,120.4704,-11.1330,.1266,.1131)
# P35. MUSIC remains the P21 prior for the dormitory registration.
X,Y,Z,AZ=-286.259255,208.919167,-.69,-.495828
CX,CY,CZ,CA,PITCH=-234.87,80.47,-.69,1.61,18.30
INNER,LANE,N=37.70,1.22,8
SPRINT=10
SPAN=(400.-2*pi*(INNER+.3))/4
OUTER=INNER+LANE*N
WIDTH,LENGTH=68.,100.
APRON=57.1
WEST,EAST,SOUTH,NORTH=-60.635,56.784,-77.553,77.024
# The north runoff is wider than the south. It meets the east stand at
# a mitre. The green flat paving does not continue behind the stands.
RIM=66.324
JOIN=SPAN+sqrt(RIM**2-EAST**2)
SY=75.09
# Two sand boxes per strip. The pairs are staggered in 3-05_d.
JUMPS=((-56.142,-44.427,44.621),(51.437,-45.028,44.023))
MASTS=((-58.654,-67.414),(-58.813,74.669),(54.569,-68.193),(53.185,73.714))
LANE_ONE=INNER+LANE*.5
TRACK_META=(X,Y,Z,AZ,SPAN,APRON,CX,CY,CZ,CA,PITCH,WEST,EAST,SOUTH,NORTH,RIM,JOIN)


def rotate(cx,cy,deg,u,v):
    a=radians(deg)
    return cx+u*cos(a)-v*sin(a),cy+u*sin(a)+v*cos(a)


def oval(x,y):
    return rotate(X,Y,AZ,x,y)


def apron(x,y,margin=0.):
    u,v=rotate(0,0,-AZ,x-X,y-Y)
    return (WEST-margin<=u<=EAST+margin and
            (SOUTH-margin<=v<=(NORTH if u<0 else JOIN)+margin or
             hypot(u,v-SPAN)<=RIM+margin or hypot(u,v+SPAN)<=APRON+margin))


def ground(x,y):
    if apron(x,y):
        return Z+.045
    u,v=rotate(0,0,-CA,x-CX,y-CY)
    if abs(u)<45.37 and abs(v)<15.905:
        return CZ
    import banks
    if banks.within(x,y):return banks.COURT
    return None
