"""Illustrative service-door approaches, shared by mesh and two walkers.

The 1-07_l view shows the raised plinth but does not resolve these doors.
The positions and stair section are design assumptions for circulation tests.
Local X runs along the wall. Local Y points inwards.
"""


# outward normal, centre of door in plan, width, landing depth, treads and levels
def exits():
    for direction,x in ((-1,-17.28),(1,33.48)):
        for a in (-34,-14,13,31):
            yield (direction,0,x,41.3+direction*a,4.42,2.325,17,.339,-2.584,0.)
    for x in (-10.81,27.01):
        yield (0,1,x,82.73,4.67,2.318,17,.339,-2.584,0.)


EXITS=tuple(exits())


def landing(x,y):
    for i,j,u,v,w,l,n,d,z,top in EXITS:
        a,b=x-u,y-v
        t=a*i+b*j
        if abs(a*j-b*i)<w*.5 and 0<=t<=l+(n+.5)*d:
            return z+(top-z)*min(1.,max(0.,(l+(n+.5)*d-t)/(n*d)))
    return None
