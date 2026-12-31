"""Humanities building. Archive camera matches in notes/humanities.md.

Positions are in the avenue frame. The first six entries of SHAPE are
the NE corner in plan, length west to east, span, yaw CCW, cap height.
The remaining values set window pitches, top centre and underside.
"""
from math import radians,cos,sin

SHAPE=(-29.3756345,-65.2631161,79.1705975,43.5187383,.8942509,14.8867470,
       4.1996444,3.4275312,4.0996607,10.4504297,3.8925701,.3305225)
GARDEN=(105.7847110,51.3125893,63.5709727,-1.5184994,.4670971,-.0921928)
WINTER=(-292.3537657,49.3627272,74.9531670,-17.5274168,.1781391,.2242795)
DRONE=(3.9991624,135.9891725,12.3898486,-7.8273825,-.2563687,-.1293844)
LIBRARY=(-126.4570944,35.1848048,23.2427165,-7.5111195,.2475030,-.1180698)


def windows():
    from aster import LAWN
    from crown import HOLD
    return {
        "QuadEast":("1-07","l",GARDEN,5745,1528,3208,1360,1272),
        "QuadWest":("3-12","r",WINTER,4787,3105,2547,1329,1067),
        "QuadName":("1-08","f",DRONE,3633,1,1402,1099,890),
        "QuadSide":("1-08","l",DRONE,3633,2653,1417,964,882),
        "QuadPorch":("1-08","l",DRONE,4477,2506,1990,1234,1076),
        "QuadDrive":("1-08","l",DRONE,4308,1848,1916,1276,872),
        "QuadNorth":("1-09","b",LIBRARY,2154,7,1063,1269,734),
        "QuadPlant":("1-09","b",LIBRARY,3971,507,2025,1065,920),
        "QuadStop":("1-07","l",GARDEN,3633,668,2436,1069,1017),
        # Holdout, no further correction to the cameras or dimensions.
        "QuadFar":("3-13","r",HOLD,5571,3286,2988,1244,829),
        "QuadLawn":("1-03","l",LAWN,2714,1389,596,1250,1235),
        "QuadDoor":("1-03","f",LAWN,2714,14,596,795,1235),
        # Inspection cameras. Not archival evidence.
        "QuadHead":("model","f",(-1.6,87.1,5.57,-89.11,1.,0.),1456,0,291,1456,874),
        "QuadSouth":("model","f",(-68.46,159.,4.82,-.894,1.5,0.),1536,0,376,1536,784),
        "QuadHigh":("model","f",(-83.12,129.54,51.88,13.,-51.,0.),1536,0,281,1536,974),
        "QuadGarden":("model","f",(-81.7,79.,-1.21,129.,14.,0.),1280,0,280,1280,720),
        "QuadWalk":("model","f",(-65.67,131.53,-1.484,-12.5,12.,0.),1280,0,280,1280,720),
        "QuadLane":("model","f",(-114.4,61.25,-1.461,147.,15.,0.),1280,0,280,1280,720),
        "QuadYard":("model","f",(-83.2,84.94,-1.17,124.,12.8,0.),1280,0,280,1280,720),
        "QuadWing":("model","f",(-54.73,89.26,-1.035,-119.,11.86,0.),1280,0,280,1280,720),
        "QuadDesk":("model","f",(-70.55,115.44,-1.14,12.51,2.7,0.),1280,0,280,1280,720),
        "QuadWindow":("model","f",(-12.84,105.34,-1.667,-63.35,21.,0.),1280,0,261,1280,758),
        "QuadEntry":("model","f",(-16.7,73.606,-1.812,-98.,4.62,0.),1280,0,280,1280,720),
    }

# In plan the local origin is the SW wall corner. Z stays in the avenue
# system. The new basis must be applied once before the survey frame.
KEY="humanities"
NE_X,NE_Y,LENGTH,SPAN,ANGLE,RIM,PITCH,END,SETBACK,TOP,STEP,SOFFIT=SHAPE
TURN=radians(ANGLE)
COS,SIN=cos(TURN),sin(TURN)
X=NE_X-LENGTH*COS+SPAN*SIN
Y=NE_Y-LENGTH*SIN-SPAN*COS
WEST,EAST,SOUTH,NORTH=19.,66.,13.49,33.97
DECK=13.06
APEX=15.78
GROUND=-3.624
YARD=GROUND+.076
SILL=YARD+.435
BASE=GROUND-.74
DOOR_Y=30.387
DOOR_X=LENGTH*.5
CABIN=1.6
DEEP=8.628
WIDE=15.656
PROJECT=1.504
TOPS=tuple(TOP-n*STEP for n in (2,1,0))
HEIGHT=2.143


def world(u,v,z=0.):
    return X+COS*u-SIN*v,Y+SIN*u+COS*v,z


def inverse(x,y):
    return COS*(x-X)+SIN*(y-Y),COS*(y-Y)-SIN*(x-X)


def longitudinal():
    return [SETBACK,*[LENGTH*.5+(j-7.5)*PITCH for j in range(16)],LENGTH-SETBACK]


def transverse():
    a=[SPAN*.5+(j-2.5)*PITCH for j in range(6)]
    return [a[0]-END,*a,a[-1]+END]

# Only inferred public circulation is modelled behind the doors.
# Values below locate the walkable clearances, not live access rules.
ENTRY_DEPTH=4.661
ENTRY_X=DOOR_X-WIDE*.5
ENTRY_R=DOOR_X+WIDE*.5
SOUTH_OPEN=3.346
EAST_OPEN=2.616
SOUTH_PORTAL=DOOR_X-SOUTH_OPEN/2
EAST_GATE=LENGTH-.442
STEP_D=.381
STEP_H=.145
NOSING=.019
FIRST=-DEEP-3*STEP_D
EAST_FIRST=LENGTH+PROJECT+1.062
RAMP_Y=-6.177
RAMP_START=ENTRY_R-1.274
RAMP_LENGTH=6.176
RAMP_TOE=RAMP_START+RAMP_LENGTH
RAMP_WIDTH=1.974
EAST_END=EAST_FIRST-3*STEP_D
WALL=.31
CORRIDOR=4.756
SOUTH_LEFT,SOUTH_RIGHT=DOOR_X-CORRIDOR/2,DOOR_X+CORRIDOR/2
EAST_LEFT,EAST_RIGHT=DOOR_Y-CORRIDOR/2,DOOR_Y+CORRIDOR/2


def within(x,y):
    return -131.71<x<-17.213 and -136.28<y<-51.8


def at(u,v):
    return world(u,v)[:2]


# Local road centres except the end ties which are in avenue metres.
LANE=-14.037
SIDE=-12.387
FRONT=4.86
ACCESS=6.774
WEST_LINE=((-127.98,-158.481),(-127.316,-147.928),(-126.91,-143.317),
           (-125.54,-139.881),(-122.702,-135.148),(-120.988,-131.432),
           at(SIDE,-18.),at(SIDE,LANE),at(SIDE,-6.),at(-12.238,24.847),
           at(-12.172,43.951),at(-12.026,49.082),(-120.648,-55.328))
TOP_LINE=((-154.116,-52.874),(-137.44,-54.406),WEST_LINE[-1],(-82.164,-55.881),
          (-36.768,-55.614),(-23.721,-55.623),(-15.183,-55.764))
SOUTH_LINE=(at(SIDE,LANE),at(4.,LANE),at(83.,LANE),at(94.2,LANE))
EAST_LINE=((-25.98,-162.873),(-25.761,-135.085),at(82.287,LANE))
MAIN_GATE=(at(EAST_FIRST,DOOR_Y),at(95.,DOOR_Y))
