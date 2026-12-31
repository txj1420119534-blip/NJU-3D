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
        "QuadCurb":("1-08","f",DRONE,4984,53,2417,1386,1212),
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
        "QuadClear":("model","f",(-68.044,124.323,-1.889,-.894,9.,0.),1280,0,252,1280,776),
        "QuadLobby":("model","f",(-68.161,116.804,-1.453,-.894,1.71,0.),1280,0,280,1280,720),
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


def metadata():
    return dict(origin=(X,Y,TURN),court=(WEST,EAST,SOUTH,NORTH),
                door=(DOOR_X,DOOR_Y),levels=(YARD,SILL),edge=(FIRST,EAST_FIRST),
                stair=(STEP_D,STEP_H,NOSING),ramp=(RAMP_START,RAMP_TOE,RAMP_Y,RAMP_WIDTH),
                heads=(ENTRY_X,ENTRY_R,-DEEP,-ENTRY_DEPTH,EAST_GATE),
                width=CORRIDOR,access=(SOUTH_OPEN,EAST_OPEN))


def level(x,y,terrain):
    a,b=inverse(x,y)
    if WEST<=a<=EAST and SOUTH<=b<=NORTH:return SILL
    if abs(b-RAMP_Y)<RAMP_WIDTH*.5 and RAMP_START<=a<=RAMP_TOE:
        return SILL+(YARD-SILL)*(a-RAMP_START)/RAMP_LENGTH
    if ENTRY_X<=a<=ENTRY_R and -DEEP<=b<-ENTRY_DEPTH:return SILL
    if SOUTH_LEFT<=a<=SOUTH_RIGHT and -ENTRY_DEPTH<=b<=SOUTH:return SILL
    if EAST<=a<=EAST_GATE and EAST_LEFT<=b<=EAST_RIGHT:return SILL
    start=-.5*STEP_D-NOSING
    if abs(a-DOOR_X)<=4.256 and FIRST+start<=b<=-DEEP:
        return YARD+STEP_H*min(3.,.5+(b-FIRST+NOSING)/STEP_D)
    if abs(b-DOOR_Y)<=3.828 and EAST_GATE<=a<=EAST_FIRST-start:
        return YARD+STEP_H*min(3.,.5+(EAST_FIRST-a+NOSING)/STEP_D)
    return terrain+.076

def path(key,caption,speed,controls):
    return key,"文科楼 · "+caption,speed,[at(u,v) for u,v in controls]


D=DOOR_X
E=DOOR_Y
R=RAMP_Y
CORNER=((D,8.386),(D,12.731),(D,15.718),(D+.389,18.082),
        (D+1.277,20.214),(D+2.998,22.537),(D+5.112,24.421),
        (D+8.493,26.808),(D+12.36,28.572),(D+15.849,29.806),
        (D+18.124,30.29),(D+20.56,E),(D+24.266,E),(D+26.39,E),
        (69.142,E),(73.783,E),(77.614,E),(79.926,E),(81.82,E),(85.673,E))
RAMP=((D,-3.862),(D+.039,-4.821),(D+.343,-5.473),(D+.921,-5.936),
      (D+1.712,R-.007),(42.48,R),(44.74,R),(46.56,R),(49.62,R),
      (51.76,R),(52.615,R-.081),(53.062,-6.504),(53.379,-7.081),
      (53.436,-7.819),(53.45,-9.641),(53.484,-11.74),(53.947,-13.005),
      (55.026,-13.814),(56.843,LANE),(61.326,LANE),(68.022,LANE))
WALKS=(
 path("QuadThrough","南门经天井到东门（室内推定）",1.118,(
      (D,LANE),(D,-11.457),(D,-9.293),(D,-6.517),(D,-4.492),(D,1.973),
      *CORNER,(88.961,E),(91.915,E),(94.741,E))),
 path("QuadReverse","东门穿楼至南侧坡道（室内推定）",1.085,(
      (94.701,E),(91.835,E),(88.976,E),*reversed(CORNER),
      (D,5.473),(D,.02),*RAMP)),
 path("QuadRampIn","侧坡上行转进院内（推定）",.949,(
      *reversed(RAMP),(D,.087),(D,5.149),(D,10.462),(D,12.58),(D,14.794),
      (39.188,16.906),(38.36,18.237),(36.372,19.721),(33.266,20.759),
      (29.417,21.555),(25.366,21.927),(22.328,22.077))),
 path("QuadRear","西停车带绕北翼至大道",1.461,(
      (4.,LANE),(-2.317,LANE),(-6.06,LANE),(-8.451,-13.741),
      (-10.422,-12.753),(-11.897,-10.702),(-12.38,-8.017),(-12.403,-3.126),
      (-12.33,7.281),(-12.306,18.415),(-12.224,30.311),(-12.184,42.934),
      (-12.079,48.929),(-11.762,51.272),(-10.543,53.136),(-8.765,54.001),
      (-5.866,54.227),(1.017,54.184),(18.044,53.946),(34.14,53.722),
      (53.496,53.454),(71.936,53.191),(83.937,53.03),(91.008,52.916))),
)
KEYS={key for key,*_ in WALKS}


def view(key,x,y,z,u,v,height,blend):
    a,b=inverse(x,y)
    if key=="QuadRear":
        # Glance toward the two wings from the road. Keep the horizon
        # stable through the north-west turn and on the grade change.
        side=blend(b,-7.,8.)*blend(b,43.,28.)
        back=blend(a,-5.,14.)*blend(a,80.,61.)
        u+=3.973*side
        v-=4.766*back
        height+=3.14*(side+back)
    if key=="QuadThrough":
        height+=1.188*blend(b,9.,16.)*blend(a,61.,49.)
        if a>75.:
            # Beyond the east door the Star is just to the right.
            turn=blend(a,75.,92.)
            v-=2.762*turn
            height+=1.484*turn
    if key=="QuadRampIn":
        height+=.826*blend(b,11.,17.)
    return u,v,height
