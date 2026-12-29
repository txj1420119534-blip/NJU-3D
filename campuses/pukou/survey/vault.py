"""Working metres in the avenue frame. The two panorama poses are relative
to the main south wall, not the projecting low wings. No absolute heights.
"""
from math import sqrt

X,Y,Z=-394.55,217.68,-.746
WALL=23.29
EYE=(29.06704,61.48605,1.65056,-31.46046,-2.20862,-.09829)
AIR=(-1.69499,88.92310,56.93737,-2.84889,-1.09234,-.00924)
SPAN,CROWN,SPRING,SOFFIT,REACH,LENGTH=26.33,23.93,10.58,3.17,7.73,77.41
CORE,EDGE,TOP,LINTEL,SILL=3.62,16.06,16.23,13.76,10.40
INSIDE,OUTSIDE,DEPTH,HEIGHT=9.91,28.73,5.12,5.10
CANOPY,PORCH,LEVEL,PILLAR=5.51,5.61,5.43,4.11
PILLAR_OFFSET=1.35
EAVE,INSET,LIP,BEVEL=3.41,3.63,.62,.95
BACK=LENGTH-2*REACH


def measures():
    return (SPAN,CROWN,SPRING,SOFFIT,REACH,LENGTH,CORE,EDGE,TOP,LINTEL,SILL,
            INSIDE,OUTSIDE,DEPTH,HEIGHT,CANOPY,PORCH,LEVEL,PILLAR,EAVE,INSET,LIP,BEVEL)


def campus(camera):
    x,s,z,*ang=camera
    return (X+x,s-Y,Z+z,*ang)


def arc(u,inner=False):
    """Fractional chord abscissa u in [-1,1], local south spring and crown."""
    w,h,b=SPAN,CROWN,SPRING
    if inner:w,h,b=w-INSET,h-SOFFIT,b-LIP
    sag=h-b
    r=(w*w+sag*sag)/(2*sag)
    x=w*u
    return x,-REACH+(REACH-EAVE)*u*u+(BEVEL if inner else 0.),h+sqrt(r*r-x*x)-r


def corner(u,inner=False,north=False):
    x,y,z=arc(u,inner)
    return x,BACK-y if north else y,z

# The outdoor apron lies at Z. Measured against the entry height, the
# three risers and short western incline are adjustable, with no claim
# of barrier-free access.
FLOOR=.414
FIRST=-5.61
GOING=.417
N=3
LAND=FIRST+N*GOING
RAMP=-7.28
WIDTH=1.41
SPORTS_BASE=(X,Y,Z,WALL,BACK,INSIDE,DEPTH,OUTSIDE,HEIGHT,FLOOR,FIRST,GOING,N,RAMP,WIDTH)


def ground(x,y):
    u,v=x-X,y-Y
    if abs(u)<INSIDE and FIRST-.2<=v<0:
        start=FIRST if abs(u-RAMP)<=WIDTH/2 else FIRST-GOING/2
        return Z+FLOOR*min(1.,max(0.,(v-start)/(N*GOING)))
    if abs(u)<=WALL and 0<=v<BACK or INSIDE<=abs(u)<OUTSIDE and -DEPTH<=v<0:
        return Z+FLOOR
    return None
