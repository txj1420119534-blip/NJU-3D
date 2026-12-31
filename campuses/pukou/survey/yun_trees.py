"""Streetside signatures on the hospital bend, units in metres.

Positions 0..15 under TRUNKS locate white marks in 2-17. Station
along the centreline is more reliable here than distance to pavement.
"""
from math import atan2,cos,pi,sin

import shapely as sh

import dining
import yun_lane as a
import yun_wood

TRUNKS=[(15,565),(129,527),(245,467),(284,453),(355,422),(393,409),
        (424,396),(488,394),(529,390),(574,378),(621,371),(672,364),
        (726,362),(829,353),(907,345),(945,342)]
SECOND=[(835,241),(873,238),(797,250),(730,262),(658,280)]
# (Station, distance to axis, height scale). Interpolate in the larger
# gaps and around the corner where the white marks are obscured.
VALUES=[
    (-50.22,6.544,1.17),(-37.54,6.375,1.079),(-20.83,6.714,1.16),
    (-16.0,6.634,1.207),(-5.96,6.928,1.12),(-1.03,6.727,1.074),
    (3.001,6.979,1.185),(7.55,6.354,1.131),(11.39,6.291,1.061),
    (16.698,6.466,1.134),(21.38,6.451,1.245),(26.63,6.438,1.12),
    (31.32,6.443,1.16),(41.07,6.38,1.112),(48.58,6.543,1.041),(52.24,6.379,.944)]
# Keep the opening at station -44 for the path north of house 25.
INTERPOLATED=[(-31.895,6.561,1.191),(-26.476,6.71,1.13),
              (-10.989,6.765,.91),(36.103,6.474,1.107),(44.764,6.606,1.022),
              (56.11,6.609,1.067)]
FOOT=(-642.957,127.456)
TOP=5.602
SHOULDER=4.854
BEND=.413
REACH=.618
CAR=(10.175,-4.104)


def west():
    import jinling_lane
    return sh.LineString([*jinling_lane.rise(),*a.JINLING])


def pose(d,w,scale):
    r=west()
    t=d+r.length-sh.LineString(a.JINLING).length
    before=r.interpolate(t-.631)
    after=r.interpolate(t+.631)
    angle=atan2(before.x-after.x,after.y-before.y)
    p=r.interpolate(t)
    return p.x-w*cos(angle),p.y-w*sin(angle),scale


def posts():
    # Single cantilever visible just beyond the green coach in 3-04.
    # Remaining heads continue the pattern, at illustrative intervals.
    return [(*FOOT,pi-.238),(*a.side(48.46,8.911,2.317)[:2],pi-.336),
            (*a.side(78.66,7.318,2.704)[:2],pi-.481),
            (*a.side(111.472,7.263,2.704)[:2],pi-.68),
            (*a.side(144.195,7.352,2.704)[:2],pi-1.019),
            (*a.side(176.957,7.195,2.704)[:2],pi-1.161)]


def within(x,y):
    """Suppress generic objects on the replanted bend."""
    return (yun_wood.within(x,y) or
            -665.73<x<-648. and 55.1<y<118. or
            -665.73<x<-628.5 and 114.<y<170.)
