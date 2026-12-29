"""Working field coordinates in the avenue frame, metres, degrees.

XY comes from the two coupled panorama stations. Retain the standard
400 m layout as an adjustable hypothesis within the uncertain outer edge.
"""
from math import radians,sin,cos,hypot,pi

MUSIC=(-291.5412,-124.3362,120.4704,-11.1330,.1266,.1131)
# Conditional metric fit, holding the pitch and track widths constant.
X,Y,Z,AZ=-283.89,205.58,-.69,-.28
CX,CY,CZ,CA,PITCH=-234.87,80.47,-.69,1.61,18.30
INNER,LANE,N=36.5,1.22,8
SPAN=(400.-2*pi*(INNER+.3))/4
OUTER=INNER+LANE*N
WIDTH,LENGTH=68.,101.
APRON=57.1
LANE_ONE=INNER+LANE*.5
TRACK_META=(X,Y,Z,AZ,SPAN,APRON,CX,CY,CZ,CA,PITCH)


def rotate(cx,cy,deg,u,v):
    a=radians(deg)
    return cx+u*cos(a)-v*sin(a),cy+u*sin(a)+v*cos(a)


def oval(x,y):
    return rotate(X,Y,AZ,x,y)


def apron(x,y,margin=0.):
    u,v=rotate(0,0,-AZ,x-X,y-Y)
    return (hypot(u,max(0.,abs(v)-SPAN))<=APRON+margin or
            abs(u)<=54.+margin and abs(v)<=64.+margin)


def ground(x,y):
    if apron(x,y):
        return Z+.045
    u,v=rotate(0,0,-CA,x-CX,y-CY)
    if abs(u)<45.37 and abs(v)<15.905:
        return CZ
    if (abs(x+445.345)<17.465 and abs(y-203.95)<62.255 or
            abs(x+471.4)<8.595 and abs(y-250.6)<15.35):
        return 1.413
    return None
