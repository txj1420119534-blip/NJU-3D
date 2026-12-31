"""Kongzi Road between the residence ring and Xingzhi Road, in metres.

Direction follows the dashed centre line eastward. Return to the
older survey on both ends and retain the unmodified OSM centre line.
"""
from math import cos,sin,radians
from functools import lru_cache
import numpy as np
from shapely.geometry import LineString,Point
import verge

X,Y,Z=-290.71843,-318.20079,-1.47977
AZ=radians(-2.091437)
C,S=cos(AZ),sin(AZ)
WIDTH=7.102
RETURN_WIDTH=7.66
DASH=2.609
PITCH=7.002
FIRST=-1.11
THICK=.094
STROKES=range(-16,15)
APRON=(-317.143,-313.648)
RING=(-415.56,-322.02)
EAST=(-183.49,-322.52)
WEST=[(-652.93,-318.88),(-493.10,-322.14),RING]


def linear(t,w=0.):
    return X+t*C-w*S,Y+t*S+w*C


# Measured core. The two attenuating returns are estimated.
SUPPORT=[RING,(-399.4,-321.35),(-378.221,-319.313),(-360.291,-317.18),
         (-345.374,-316.576),*map(linear,(-42.,-27.,-14.,0.,18.,31.,48.)),
         (-219.353,-320.881),(-199.46,-322.12),EAST]


@lru_cache(maxsize=1)
def axis():
    return verge.spline(SUPPORT,.523)


@lru_cache(maxsize=1)
def offset():
    return axis().project(Point(X,Y))


def frame(t):
    u=t+offset()
    line=axis()
    m=np.array(line.interpolate(max(u-.09,0.)).coords[0])
    n=np.array(line.interpolate(min(u+.09,line.length)).coords[0])
    unit=(n-m)/np.linalg.norm(n-m)
    return np.array(line.interpolate(max(0.,u)).coords[0]),unit,np.array([-unit[1],unit[0]])


def point(t,left=0.):
    q,f,n=frame(t)
    return tuple(q+left*n)


def grade(s):
    # A near-level shared surface replaces the old cross fall of up to
    # 20 percent at the yellow line. Maintain the two ends and leave the
    # art-court floors and dormitory foundation untouched.
    x,y=s.xx,s.yy
    zroad=np.interp(x,[-416.,-386.,-361.,-339.,-329.,X,-255.,-233.,-213.,-183.],
                    [.042,-.301,-1.136,-1.751,-1.741,Z,-1.233,-1.449,-1.82,-2.492])
    a=np.asarray(axis().coords)
    mid=np.interp(x,a[:,0],a[:,1])
    def ramp(t):
        u=np.clip(t,0.,1.)
        return u*u*(3.-2.*u)
    t=y-mid
    # Preserve the southern flower bed level but ease the rapid rise
    # across the open lawn. Both pale paths slope into the street.
    patch=ramp((x+387.)/27.)*ramp((-279.-x)/12.7)
    patch*=ramp((t-3.)/3.67)*ramp((53.-t)/11.)
    target=zroad-THICK+np.interp(t,[0.,5.,9.,17.,25.,35.,48.,55.],
                                [.0,.051,.36,1.173,2.268,3.339,4.276,4.536])
    s.zz+=patch*(target-s.zz)
    influence=ramp((x+414.)/26.)*ramp((-184.-x)/27.)
    influence*=ramp((t+12.45)/5.6)*ramp((16.9-t)/9.6)
    s.zz+=influence*(zroad-THICK+.0024*t-s.zz)


def walks():
    return [("OrchardRoad","孔子路 · 从东侧路口向西看艺术院和草坪",1.41,
             [point(t,-.749) for t in (27.1,17.35,12.6,5.,-.941,-8.33,
                                       -17.1,-24.3,-34.45,-41.73,-52.743,-62.11)]),
            ("OrchardStreet","孔子路 · 从草坪南段回望路口",1.467,
             [point(t,1.52) for t in (-44.8,-34.03,-26.73,-19.061,-8.224,
                                       .057,8.13,17.,24.47,33.71)])]
