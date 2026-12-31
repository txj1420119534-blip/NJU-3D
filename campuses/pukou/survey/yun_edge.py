"""Visible nursery, Yun Lake and the two street edges in the avenue frame.

The city and original campus polygons are left intact in survey/. Use
this outline for draping, collision and framing only. The white hoarding
and the metal fence visible in the panoramas are not land-title data.
"""
from math import hypot

WATER=1.12
LAKE="w89782243"

# From Qiaokang Rd counterclockwise to the return on Yonggu Rd.
# Tie coordinates refer to preserved vertices of way 89782182.
START=(-582.49,346.89)
END=(-785.57,-73.45)
WHITE=[(-598.35,341.248),(-631.249,339.883),(-668.94,338.154),
       (-700.65,337.86),(-734.843,337.439),(-759.59,335.017),
       (-776.642,333.552),(-785.311,333.172),(-789.306,331.791),
       (-792.152,329.638),(-792.952,326.39)]
RAIL=[(-793.032,307.733),(-793.183,266.337),(-793.252,216.643),
      (-793.394,168.834),(-793.673,125.43),(-793.974,78.183),
      (-794.29,26.014),(-793.836,6.63),(-791.843,-21.29)]
SIDE=WHITE+RAIL


def perimeter(shape):
    """Replace just the deflected NW arc, preserving ring orientation."""
    from shapely import Polygon
    ring=list(shape.exterior.coords)[:-1]
    def at(target):
        distances=[hypot(x-target[0],y-target[1]) for x,y in ring]
        if min(distances)>.12:raise ValueError("Check western boundary ties")
        return distances.index(min(distances))
    i,j=at(END),at(START)
    if not i<j:raise ValueError("Boundary orientation changed")
    after=Polygon(ring[i:j+1]+SIDE)
    if not after.is_valid:raise ValueError("Invalid nursery edge")
    return after


def replaced(a,b):
    return tuple(a) in SIDE or tuple(b) in SIDE


# Smooth banks guided by the water outline, the margin north of the
# reflections in 2-17 and the open gap in 3-05. Ground beneath the
# trees and the precise water level are uncertain.
CURVES=[
    ((-784.404,132.804),(-784.026,102.102),(-782.06,92.384),19),
    ((-780.79,85.151),(-779.346,82.738),(-771.486,82.951),9),
    ((-751.092,83.537),(-720.595,85.613),(-707.561,87.718),28),
    ((-692.624,90.062),(-687.847,104.717),(-688.921,116.513),16),
    ((-689.693,129.339),(-694.873,139.58),(-711.545,141.058),15),
    ((-727.851,142.666),(-757.154,140.333),(-769.321,139.424),25),
    ((-775.717,139.092),(-778.921,138.783),(-780.833,137.101),6),
]


def bank():
    from shapely import Polygon
    p=CURVES[-1][2]
    points=[]
    for a,b,c,n in CURVES:
        for j in range(n):
            t=j/n
            u=1-t
            points.append(tuple(u**3*x+3*u*u*t*y+3*u*t*t*z+t**3*r
                                for x,y,z,r in zip(p,a,b,c)))
        p=c
    shape=Polygon(points)
    if not shape.is_valid or not shape.exterior.is_ccw:raise ValueError("Water edge")
    return shape


def guide(lake):
    # Derive navigation from exactly the same ring as the visible water.
    g,z=lake
    return dict(water=[[round(x,4),round(y,4)] for x,y in g.exterior.coords],level=z)


def grade(s,ramp):
    """An estimated forecourt level. Retain the fall to the shore."""
    import shapely as sh
    sel=(s.xx>=-806.)&(s.xx<=-625.)&(s.yy>137.)&(s.yy<=230.)
    x,y,z=s.xx[sel],s.yy[sel],s.zz[sel]
    d=sh.distance(sh.points(x,y),s.lakes[LAKE][0])
    weight=(ramp((x+797.)/9.)*ramp((-x-628.)/21.)*
            ramp((y-139.)/10.)*ramp((225.-y)/17.)*ramp((d-3.9)/6.2))
    s.zz[sel]=z+(2.78-z)*weight
