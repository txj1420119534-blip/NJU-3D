"""Tie the nine facing houses and Dining Hall 15 to the rest of Pukou.

Inputs to bamboo_register are always the original P25 / P26 local data.
Keep these constants separate so measured grid observations do not drift
when the construction changes. All distances in metres, in dining axes.
"""
from math import hypot

FIT=(5.19677289,-2.81403019,1.04262056,1.90498995,.8209482,-.85242777)
DX,DY,TURN,GAIN,HIGH,SLOPE=FIT
SCALE=hypot(1.+GAIN*.01,TURN*.01)
COURT=(4.88895777,1.22646021,-1.03355285,1.49883213)


def shift(x,y):
    """Horizontal correction at one fixed control, plus the eave trend."""
    u,v=(x-24.)*.01,y*.01
    return DX+TURN*v+GAIN*u,DY+GAIN*v-TURN*u,HIGH+SLOPE*v


def wing(original,i):
    # The three fronts in each court share a line. Sample its X shift at
    # the middle house. Apply length correction in the long bays only.
    # Retain the corridor datum and transverse widths at each lobby.
    x,y,z,sign,top,length,width=original(i)
    if i>=22:
        dx,dy,dz,dl=COURT
        return x+dx,y+dy,z+dz,sign,top+dz,length+dl,width
    mid=17 if i<=18 else 20
    dx=shift(x,original(mid)[1])[0]
    _,dy,dz=shift(x+.5*length,y)
    return x+dx,y+dy,z+dz,sign,top+dz,length*SCALE,width
