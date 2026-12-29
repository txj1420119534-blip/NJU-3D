"""12–15 and the lawn between Kongzi Road and the former canteen.

Metric parameters in the avenue frame. See orchard_fit.py for the image
measurements. East = +X, north = +Y. Survey poses store -Y as usual.
"""
from math import radians,cos,sin

ORCHARD=(-331.629312,267.994446,26.518528,-10.981045,.186433,.222679)
GARDEN=(-348.68738,216.859754,68.476813,-12.786141,.084203,-.112796)
LENGTH,HALF,ENDS,ANGLE=54.852177,7.699215,(3.6345,2.981539),radians(.183507)
C,S=cos(ANGLE),sin(ANGLE)
# x, y, top of parapet. Long wing north at building 15.
BLOCKS={12:(-381.454517,-295.386953,20.695386),
        13:(-454.508215,-295.586638,20.950053),
        14:(-454.527654,-255.515265,22.175211),
        15:(-454.420864,-216.833608,23.35051)}
RETURNS={12:(.70497,1.240097),13:(1.803283,.25274),
         14:(1.803283,.25274),15:(-1.803283,-.25274)}


def world(i,u,v):
    x,y,_=BLOCKS[i]
    return x+C*u-S*v,y+S*u+C*v


def local(i,x,y):
    u,v,_=BLOCKS[i]
    return (x-u)*C+(y-v)*S,(y-v)*C-(x-u)*S


def outline(i):
    """Clockwise from the northern long (15) or short (12–14) wing."""
    h=LENGTH*.5
    a,b=RETURNS[i]
    east,west=ENDS
    if i==15:
        return [(-h,HALF),(h,HALF),(h,a),(h-east,a),(h-east,-HALF),
                (-h+west,-HALF),(-h+west,b),(-h,b)]
    return [(-h+west,HALF),(h-east,HALF),(h-east,a),(h,a),(h,-HALF),
            (-h,-HALF),(-h,b),(-h+west,b)]
