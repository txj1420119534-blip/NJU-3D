"""District II, 109. All dimensions are optical estimates, not seat plans.

A positive y points towards the audience and the SE corner of block A.
The direction is an interpretation of the two return windows, undercrofts
and the chamfer in the school's guide. Keep yaw and fit-out independent.
"""
from math import sin, cos, degrees, pi
import plaza

U,V=30.14,-46.1
FLOOR=plaza.LANE
ANGLE=plaza.ANGLE+3*pi/4
C,S=cos(ANGLE),sin(ANGLE)
X,Y,Z=plaza.world(U,V,FLOOR)
# Local measured features in the chamber frame.
FRAME=(.17527,-3.277935,1.170789,-7.495467,2.013483,.41499)
EXTENT=14.48067
REAR=10.111
SIDE=8.825
RETURN=EXTENT-REAR
SHOULDER=EXTENT-SIDE
DOOR=-5.823
WIDTH=1.455
STAGE=-4.7876
DECK=.3465
SCREEN=-8.9021
BACK=-9.407
DESK=-1.8406
TREAD=.28769
RISE=.159697
FLIGHT=26
TOP=RISE*FLIGHT
STEP_Y=-3.53596
AISLE=8.188
GALLERY=8.5794
CEILING=7.277
OUTLINE=[(-SIDE,-6.868),(-4.237,BACK),(4.237,BACK),(SIDE,-6.868),
         (SIDE,SHOULDER),(RETURN,REAR),(-RETURN,REAR),(-SIDE,SHOULDER)]


def world(x,y,h=0.):
    return X+C*x-S*y,Y+S*x+C*y,Z+h


def local(x,y):
    return C*(x-X)+S*(y-Y),C*(y-Y)-S*(x-X)


def uv(x,y):
    return plaza.local(*world(x,y)[:2])


def camera():
    a,b,h,yaw,pitch,roll=FRAME
    x,y,z=world(a,b,h)
    return x,-y,z,yaw-degrees(ANGLE),pitch,roll


def legacy():
    # Reference only. P39 D3 uses this eye in the old provisional room.
    a,b,h,yaw,pitch,roll=FRAME
    return a-160.,217.-b,h-3.4,yaw,pitch,roll

def seat_banks():
    """Extent at each seat back. Shorten the outer banks at both folds."""
    for row in range(13):
        y=DESK+1.011+.793*row
        yield row,0.,y,13
        for side in (-1,1):
            n=5 if row<10 else (4,3,1)[row-10]
            yield row,side*(3.935+n*.225),y,n


def barrier(c,x,y,w,d,z,h,yaw=0.):
    a,b,v=world(x,y,z)
    c.obstacle("room109",a,b,w,d,v,h,ANGLE+yaw)


def passage(side):
    # Recess from the gallery door to the first separate step.
    return [(x*side,y) for x,y in [(7.21,-3.22),(SIDE,-3.912),
                                     (SIDE,-1.428),(7.21,-3.22+.731)]]


# The shared path visits both genuinely modelled stair runs and the gallery.
# Both outer doors need to be open, so it is offered only with 'review'.
def journey():
    a=[plaza.world(u,-32.028) for u in (-2.48,4.676,7.286,9.8,11.797,16.454,
                                       19.413,21.262,22.597,23.538,24.43)]
    a.extend(plaza.world(u,v) for u,v in [(25.267,-32.182),(25.953,-32.535),
             (26.37,-32.896),(26.697,-33.477),(26.869,-34.157)])
    b=[(10.457,-5.958),(9.92,DOOR),(9.163,DOOR),(8.371,DOOR),
       (7.863,DOOR+.049),(7.53,-5.566),(7.386,-5.16),(7.477,-4.671),
       (7.778,-4.264),(8.014,-3.964),(8.131,-3.56),(8.131,-2.617),
       (8.128,.678),(8.125,3.153),(8.106,4.323),(8.012,4.927),
       (7.641,5.557),(6.916,6.318),(5.745,7.533),(4.312,8.936),
       (3.603,9.284),(2.533,9.349),(.001,9.34)]
    b+=[(-x,y) for x,y in b[:10:-1]]
    b.extend([(-8.135,-3.44),(-8.032,-3.802),(-7.615,-4.089),(-6.948,-4.047),
              (-5.247,-3.502),(-4.397,-3.434),(-3.932,-3.586),(-3.716,-3.917),
              (-3.682,-4.3),(-3.686,-4.659),(-3.687,-5.17),(-3.681,-5.962),
              (-3.52,-6.541),(-3.159,-6.966),(-2.561,-7.176),(-1.65,-7.214),
              (-.139,-7.018),(.835,-6.392),(1.325,-5.453)])
    return a+[world(x,y)[:2] for x,y in b]


def guide():
    return dict(origin=(X,Y,Z,ANGLE),limit=(SIDE,REAR,EXTENT,SHOULDER),
                flight=(STEP_Y,TREAD,RISE,FLIGHT),gallery=GALLERY,stage=(STAGE,DECK))


def height(x,y):
    a,b=local(x,y)
    u=abs(a)
    if u>SIDE+.007 or b>REAR or b+u>EXTENT+.012 or b<BACK:
        return plaza.height(x,y)
    if u>7.41 and b>=STEP_Y-.5*TREAD:
        return Z+RISE*max(0.,min(FLIGHT,.5+(b-STEP_Y)/TREAD))
    if b>=GALLERY or (b>=4.684 and u+b>=12.094):return Z+TOP
    if u<=4.188 and b<STAGE+.52:
        return Z+.5*DECK*max(0.,min(2.,.5+(STAGE+.352-b)/.352))
    return Z
