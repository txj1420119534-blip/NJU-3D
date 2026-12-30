"""12–15 and the lawn between Kongzi Road and the former canteen.

Metric parameters in the avenue frame. See orchard_fit.py for the image
measurements. East = +X, north = +Y. Survey poses store -Y as usual.
"""
from math import radians,cos,sin

ORCHARD=(-331.629312,267.994446,26.518528,-10.981045,.186433,.222679)
GARDEN=(-348.68738,216.859754,68.476813,-12.786141,.084203,-.112796)
# Local resection on the hexagonal flower patterns. The housing station
# stays available so the difference can be inspected on the same scene.
MEADOW=(-332.148524,268.221999,26.014493,-10.761854,-.049471,-.244661)
KONGZI=(-290.734258,318.634245,.114214,-89.542026,-.027046,.090609)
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
# 2018 thresholds reconstructed in porch_fit.py. Extrapolate the two
# unmeasured room layouts westwards to the low roofs in the VR.
ANNEX={13:(-275.996,1.094,5.688),14:(-235.735,2.33,6.89)}
FRONT=-423.51
STEPS=6
AXIS=-417.68
# tread, rise, lower width. Upper tread is narrower at both halls.
FLIGHTS={13:(.277,.142,5.671),14:(.327,.1463,5.282)}
DOOR=4.722
PASSAGE=.776
META=dict(floors=6,pitch_m=PITCH,sill_m=SILL,centre=BLOCKS,
          threshold=AT,connecting_halls=ANNEX,portal_x=FRONT,
          risers=STEPS,flights=FLIGHTS,passage_offset=PASSAGE,door=DOOR,
          metres="local X east, Y north, Z up",
          confidence="multi-view and 2018 oblique, indoor provisional")


def bottom(i):
    return FRONT+STEPS*FLIGHTS[i][0]


def sidewalk(i):
    return ANNEX[i][1]-STEPS*FLIGHTS[i][1]-.086


def grade(site,level):
    # Override the original level pad only around the four houses.
    # Use smooth longitudinal transitions on both flanking streets.
    import numpy as np
    x,y=site.xx,site.yy
    # Ground readings at the east gables and level landings. In the
    # courtyards the picture constrains only the flanking walls. Keep the
    # joins gradual across the whole road, even with a 4 m grid.
    knots=[-319.,-306.,-296.,-283.,-271.,-264.,-253.,-241.,-230.,-219.,-207.,-196.]
    heights=[.06,-.117,-.122,sidewalk(13),sidewalk(13),.396,.711,
             sidewalk(14),sidewalk(14),2.379,2.654,3.48]
    lane=np.interp(y,knots,heights)
    level(-485,-406,-309,-196,lane,14.1)
    # The lower end of 12 stands on a separate almost flat foundation.
    level(-411,-349,-306,-285,AT[12]-.258,18.)
    level(-437,-413,-303,-202,lane,6.3)


def height(x,y):
    for i,(cy,z,_) in ANNEX.items():
        tread,rise,width=FLIGHTS[i]
        if -436.73<x<=bottom(i):
            j=max(0,min(STEPS-1,int((x-FRONT-.000001)/tread)))
            if abs(y-cy)<(DOOR if not j else width)*.5:
                return z-j*rise
    return None


def enter(i):
    y,z,top=ANNEX[i]
    y+=PASSAGE if i==13 else -PASSAGE
    return [(x,y) for x in (AXIS,-418.8,-420.91,bottom(i),FRONT,FRONT-2.1,FRONT-5.73)]


WALKS=[("OrchardHall","公寓 · 南门厅六级入室",1.07,enter(13)),
       ("OrchardExit","公寓 · 北门厅六级出门",1.09,enter(14)[::-1]),
       ("OrchardLane","公寓 · 从孔子路北上至十五幢",1.529,[
           (AXIS+.13,-319.),(AXIS+.23,-310.26),(AXIS-.51,-296.63),
           (AXIS-.45,-280.17),(AXIS+.32,-267.),(AXIS+.51,-248.26),
           (AXIS-.49,-234.35),(AXIS-.685,-219.17),(AXIS-.64,-201.2)])]


def gaze(key,x,y,z,u,v,h,s,blend):
    if key=="OrchardRoad":
        turn=blend(x,-270.,-284.)*blend(x,-306.,-294.)
        lawn=blend(x,-304.,-316.)*blend(x,-339.,-327.)
        return x-6.87+6.25*turn,y-11.37*turn+8.25*lawn,z+1.916*turn+.497*lawn
    if key=="OrchardStreet":
        turn=blend(x,-301.,-289.)*blend(x,-264.,-279.)
        return x+8.74,y+6.31*turn,z+.463*turn
    if key=="OrchardHall":
        level=blend(x,FRONT+1.596,FRONT-.389)
        target=blend(x,FRONT-.164,FRONT-4.33)
        return u,v-.84*target,z+.289*(1-level)-.406*level
    if key=="OrchardExit":
        down=blend(x,FRONT-3.95,FRONT+.51)*blend(x,FRONT+5.21,FRONT+1.417)
        return u,v+1.32*blend(x,FRONT+1.336,FRONT+5.8),z-.147-1.562*down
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
