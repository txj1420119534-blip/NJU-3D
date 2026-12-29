"""Teaching district controls. Measured with platform_fit, court_fit, platform_site.

Local u north and v west. The zero is the shadow line of the outer face
at the upper plaza elevation. Stage coordinates along the avenue, not UTM.
Camera second argument measures east (minus local v) for the shared solver.
"""
from math import sin,cos,radians

X,Y,Z,AZ=-85.466618,-266.849917,-1.354289,-.995076
SCALE=.9681609
ANGLE=radians(90.+AZ)
C,S=cos(ANGLE),sin(ANGLE)


def metres(*values):
    return tuple(t*SCALE for t in values)


EYE=(*metres(-.00963,33.177641,1.440264),.984705,-.868183,-.132998)
AIR=(*metres(-.048424,33.866700,25.141087),-5.481322,-.039720,.121583)
AXIS=(*metres(-4.239926,91.188323,19.604437),-.532149,1.368207,.348094)
YARD=(*metres(-.056282,-20.733898,2.819135),-2.014422,-.833781,.309197)
PITCH,END,POST,GAP,LOW,HIGH,BEAM,H=metres(7.291826,17.274967,.940887,5.866784,
                                         5.007948,7.187170,9.00656,14.533802)
TOE,GO,RISE,HALF,TILE,FIRST=metres(-11.457644,.299287,.150606,7.247561,2.048242,.186625)
U,M,L,B,DZ,EDGE=metres(31.171978,32.861667,44.248537,46.715524,.145231,7.307384)
INSIDE,REAR,CENTER,REAR_H,LAWN,BRONZE,BASE,DAIS=metres(18.393542,66.668945,12.167015,
                                         14.978271,1.168328,7.135876,39.995852,4.105378)
LIP,CEILING,OFFSET,PIER,BRIDGE,RAIL,CAP=metres(13.728452,5.243754,4.018958,.64212,
                                              5.446329,4.902571,7.266334)
WINDOW,SPAN,HEAD,SILL,SOUTH,NORTH=metres(6.067482,7.609057,4.945168,2.895501,17.573173,17.64503)
DECK=15*RISE
GROUND=-15*DZ
MID=-6*DZ
LEVELS=(GROUND,MID,0.,DECK,LAWN)


def world(u,v,z=None):
    xy=(X+C*u-S*v,Y+S*u+C*v)
    return xy if z is None else (*xy,Z+z)


def local(x,y):
    return (x-X)*C+(y-Y)*S,(y-Y)*C-(x-X)*S


def campus(camera):
    u,s,h,hdg,p,r=camera
    x,y,z=world(u,-s,h)
    return x,-y,z,hdg-90.-AZ,p,r
