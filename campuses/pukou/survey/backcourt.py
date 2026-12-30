"""Rough local registration of the rear service yard in the campus frame."""
from math import radians,cos,sin
import twin as t
import verge

SOUTH=(-323.69556,-194.040311)
A=radians(1.042944)
WIDTH,LENGTH,TOP=19.093805,21.385055,12.06091
WEST=(-353.324079,-164.561548)
WEST_LENGTH,WEST_TOP=21.6434,11.615265
R,V,W,D,CAP=1.668856,44.241238,5.926492,7.000397,18.945873
GARAGE=(-342.050047,-182.604218,radians(-44.873875),20.283888,5.361388,9.569779)
# The short lean-to terminates in a blue sheet near the small door.
LEAN=(-344.932,-165.73,radians(-119.54),10.28,2.977,9.259)
GLASS=(-304.607453,-170.446018,6.129869,3.482792,8.606607,13.151445)
LEVEL=6.664267
TALL=34.929
LIGHT=(-313.352,-186.817,5.273,2.853)
GATE=-4.565
DEPTH=.091


def at(x,y,a,u,v):
    return x+cos(a)*u-sin(a)*v,y+sin(a)*u+cos(a)*v


def south(u,v):
    return at(*SOUTH,A,u,v)


def west(u,v):
    return at(*WEST,A,u,v)


UL=t.local(*west(WEST_LENGTH,0.))[0]
UR=t.local(*south(0.,LENGTH))[0]


def footprint():
    from shapely import Polygon
    return Polygon([SOUTH,south(WIDTH,0.),t.place(-20.24,TALL),
                    t.place(UR,TALL),south(0.,LENGTH)])


def grade(s,level):
    """Blend the new flat into the ridge, preserving the bend and its shoulders."""
    import numpy as np
    x,y=s.xx,s.yy
    old=s.zz.copy()
    rise=np.clip((-y-171.)*.0097,0.,.236)
    z=LEVEL-DEPTH+rise
    level(-353.,-303.,-192.3,-162.,z,11.)
    level(-353.,-329.,-171.,-159.6,z,12.)
    # Stair court. Terrestrial street and shop doors still control the
    # foot of the first riser. The change of grade stays beneath the wings.
    u,v=t.local(x,y)
    a=np.clip((v-13.71)/8.864,0.,1.)*np.clip((20.-abs(u))/11.,0.,1.)*np.clip((42.-v)/9.,0.,1.)
    s.zz+=a*a*(3.-2.*a)*(t.DECK-.161-s.zz)
    gate=(x>-371.)&(x<-277.)&(y>-217.)&(y<-128.)
    along,left=verge.distances(x[gate],y[gate])
    k=np.clip((left-5.98)/4.226,0.,1.)
    s.zz[gate]=old[gate]+k*k*(3.-2.*k)*(s.zz[gate]-old[gate])


def entry(a,d):
    return verge.road(GATE+a,d)


# Continuous centre line from the public road to the exterior door.
PATH=[entry(0.,d) for d in (1.027,2.951,4.877,7.646,9.518)]
PATH+=[(-340.198,-174.652),(-338.819,-173.851),(-337.314,-173.444),(-335.473,-173.224),
       (-334.026,-173.391),(-332.67,-173.91),(-331.4,-174.826),(-330.502,-176.05),
       (-330.051,-177.445),(-329.415,-178.66),(-328.393,-179.654),south(-3.361,13.87),
       south(-1.805,13.837)]
WALKS=[("TwinService","双亭园 · 沿弯道进后院，开放性待核",1.179,PATH)]


def gaze(x,y,z,u,v,h,d,blend):
    watch=blend(d,4.267,11.684)*blend(d,21.487,14.713)
    px,py=t.place(-1.,V)
    u+=watch*(px-u)
    v+=watch*(py-v)
    h=z+.286+watch*3.023
    return u,v,h
