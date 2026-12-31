"""Star monument and camera control, working metres along Central Avenue.

The combined estimate depends on the assumed width of the hall. Z is
particularly sensitive to tilt. No survey-grade absolute height is known.
"""
from meridian import DRUMS as RINGS,EYE_HALF

X,Y,Z=2.50,-73.90,-3.54
RADIUS=RINGS[0][0]
TIP=15.19
COLLAR=7.53
MAST=(-34.1,106.5,48.2)
LAWN=(3.70343,116.73311,-1.3866,-2.33014,1.23005,-.04081)
DRONE=(1.46832,113.22294,14.28243,-1.08627,-10.19191,.14122,964.65136)
AVENUE=(4.44855,135.55757,12.44806,-8.92252,-.22939,.18790)
EAST=(106.17988,57.65706,58.44856,-89.55748,2.57573,.99816)


def measures():
    return (X,-Y,Z,RADIUS,TIP,COLLAR,*MAST)


def ground(x,y):
    from math import hypot
    r=hypot(x-X,y-Y)
    if r>RADIUS+EYE_HALF:
        return None
    h=0.
    prev=0.
    for radius,z in RINGS:
        h+=(z-prev)*min(1.,max(0.,(radius+EYE_HALF-r)/(2.*EYE_HALF)))
        prev=z
    return Z+h
