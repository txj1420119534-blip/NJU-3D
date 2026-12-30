"""Two foot approaches at the south gate, meeting the portico walks."""
import gate_house
from stations import ENTRY

KEYS=("GateWestCross","GateEastCross")
NORTH=-439.02
WIDTH=22.
SOUTH=NORTH-WIDTH
CROSSINGS=(-42.77,42.15)
GAPS=tuple((x-2.54,x+2.54) for x in CROSSINGS)
WALK_Y=-466.387


def guide():
    return dict(width=WIDTH,north=NORTH,south=SOUTH,crossings=list(CROSSINGS),
                opening=5.08,apron=[-45.76,45.81,NORTH-.14,-432.685,ENTRY+.084],
                walk=[WALK_Y-2.148,-464.533,.084],paving=.077)


def level(x,y,base):
    # The central 3.55 m of each opening has a continuous deck up to
    # the raised separator. Thin paint does not affect gait.
    if y<SOUTH+.113:return base+.011
    if y<NORTH-.14:return base+.004
    if y<=-432.685 and -45.76<=x<=45.81:return ENTRY+.084
    return gate_house.level(x,y,base)


def walks():
    paths=[]
    for i,(name,x,title) in enumerate(zip(KEYS,CROSSINGS,("西","东"))):
        end=gate_house.walks()[i][3][0]
        d=abs(x)
        k=-1 if x<0 else 1
        path=[(18.41,WALK_Y),(25.11,WALK_Y),(34.69,WALK_Y),
              (d-4.15,WALK_Y),(d-2.437,WALK_Y+.061),(d-1.064,WALK_Y+.464),
              (d-.249,-465.063),(d,-463.989),(d,-462.347),(d,-460.222),
              (d,-456.1),(d,-446.739),(d,-441.4),(d,-439.47),
              (d-.243,-437.994),(d-1.296,-436.46),(d-3.584,-435.592),
              (34.811,-435.288),(25.761,-434.91),(21.1,-433.741),
              (17.432,-431.33),(15.434,-428.545),(14.09,-422.964),
              (13.935,-417.766),(14.265,-413.458),(15.246,-411.257)]
        control=[(k*u,v) for u,v in path]+[end]
        paths.append((name,"从学府路南侧过街到南一门"+title+"廊",1.412,control))
    return paths


def gaze(x,y,z,u,v,h,blend):
    side=-1 if x<0. else 1
    # First sweep across the gate while crossing. After the turn,
    # notice the island, then look up to the porch just before entry.
    a=blend(y,-463.88,-454.36)*blend(y,-437.99,-445.32)
    u+=a*.50*(side*12.1-x)
    v+=a*.50*(-394.11-y)
    h+=a*1.62
    b=blend(y,-439.22,-435.4)*blend(y,-430.55,-434.81)
    u+=b*.34*(-x)
    v+=b*.34*(-431.26-y)
    h-=b*.266
    c=blend(y,-426.91,-417.25)
    u+=c*.48*(side*21.37-x)
    v+=c*.48*(-400.7-y)
    h+=c*.55
    return u,v,h
