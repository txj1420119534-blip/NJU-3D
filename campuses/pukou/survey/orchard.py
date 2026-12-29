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

# Estimated from orthorectified upper storeys. Z is relative to the
# science hall threshold, not local terrain. Amenity rooms are assumed.
PITCH=3.213
SILL=.865
PARAPET=.987
PLINTH=PITCH*6+PARAPET
AT={i:z-PLINTH for i,(x,y,z) in BLOCKS.items()}
# Independent annexes, west edge -437. East porch and two risers are
# inferred from the aerial doorway and the centre stripe on the guide.
# index : centre y, threshold z, top z
ANNEX={13:(-275.744,1.265,5.688),14:(-235.681,2.468,6.89)}
FRONT=-423.51
TREAD,RISE=.369,.133
THRESHOLD=FRONT+1.362
BASE=THRESHOLD+TREAD*2
AXIS=-417.68
META=dict(floors=6,pitch_m=PITCH,sill_m=SILL,centre=BLOCKS,
          threshold=AT,connecting_halls=ANNEX,portal_x=FRONT,
          metres="local X east, Y north, Z up",confidence="multi-view, ground floor provisional")


def grade(site,level):
    # Override the original level pad only around the four houses.
    # Use smooth longitudinal transitions on both flanking streets.
    import numpy as np
    x,y=site.xx,site.yy
    south=AT[13]-.258
    middle=AT[14]-.258
    north=AT[15]-.258
    knots=[-307.,-285.,-276.,-265.,-245.,-236.,-227.,-205.,-197.]
    heights=[south,south,ANNEX[13][1]-2*RISE-.086,middle,middle,
             ANNEX[14][1]-2*RISE-.086,north,north,3.763]
    level(-485,-406,-307,-198,np.interp(y,knots,heights),14.1)
    level(-486,-423,-305,-286,south,8.)
    level(-486,-423,-266,-245,middle,7.7)
    level(-486,-423,-227,-206,north,8.1)
    level(-412,-349,-306,-285,AT[12]-.258,19.6)
    for i,(cy,z,top) in ANNEX.items():
        level(-437,-418,cy-4.15,cy+4.15,z-2*RISE-.086,3.85)


def height(x,y):
    for cy,z,_ in ANNEX.values():
        if abs(y-cy)<2.625 and -436.73<x<=BASE:
            return z-RISE if x>THRESHOLD+TREAD else z
    return None


def enter(i):
    y,z,top=ANNEX[i]
    return [(x,y) for x in (AXIS,-418.8,-420.91,BASE,THRESHOLD,FRONT,FRONT-2.1,FRONT-5.73)]


WALKS=[("OrchardHall","公寓 · 13、14 幢之间的门厅推定",1.07,enter(13)),
       ("OrchardExit","公寓 · 14、15 幢之间出门厅推定",1.09,enter(14)[::-1]),
       ("OrchardLane","公寓 · 从孔子路北上至十五幢",1.529,[
           (AXIS+.13,-319.),(AXIS+.23,-310.26),(AXIS-.51,-296.63),
           (AXIS-.45,-280.17),(AXIS+.32,-267.),(AXIS+.51,-248.26),
           (AXIS-.49,-234.35),(AXIS-.685,-219.17),(AXIS-.64,-201.2)])]


def gaze(key,x,y,z,u,v,h,s,blend):
    if key=="OrchardLane":
        # Look diagonally towards the east and west gables, then the
        # entrance halls, without walking sideways through the lane.
        f=blend(y,-318,-306)*(1-blend(y,-306,-295))
        w=blend(y,-301,-288)*(1-blend(y,-286,-274))
        w+=blend(y,-278,-265)*(1-blend(y,-264,-252))
        w+=blend(y,-240,-225)*(1-blend(y,-222,-210))
        q=blend(y,-257,-246)*(1-blend(y,-246,-238))
        return (x+8.5*f-7.6*w-5.6*q,y+6.41,z+4.18*f+4.35*w+.81*q)
    return u,v,h
