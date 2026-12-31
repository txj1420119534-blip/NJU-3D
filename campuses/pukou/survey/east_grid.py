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

# See avenue_register.py. These two stations use the original dining axes.
LIFTED=(-34.91612808,-129.30687201,13.25605748,-7.54845379,-.15115343,-.31587616)
LOW=(-30.87065729,-128.90625199,1.34675837,-124.24660472,.74058057,.84001228)
PAIR=(-.45648833,.76843856)
GRATES=((-38.805352,129.390291),(-38.81328,128.67907),
        (-22.791725,129.693637),(-22.796707,128.986917))
AXIS=-30.8017661
LEGACY=-36.165
SHIFT=AXIS-LEGACY
RIM=.317
WEST=.5*(GRATES[0][0]+GRATES[1][0])-RIM
EAST=.5*(GRATES[2][0]+GRATES[3][0])+RIM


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
