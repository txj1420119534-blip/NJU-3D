"""Readings at 1600 × 900 in the NJU film. All lengths in architectural metres.

A small control residual is local agreement with the assumed modules, not a
survey. Door sizes and ceiling heights are regularisers. No pixel data here.
"""
from math import hypot

SOURCE='https://www.nju.edu.cn/info/3401/486971.htm'
WEST=(-12.173,-4.87)
EAST=(-10.579,-.372)
HEIGHT=8.543
SPAN=hypot(EAST[0]-WEST[0], EAST[1]-WEST[1])
U=tuple((x-y)/SPAN for x,y in zip(EAST,WEST))
D=(U[1],-U[0])
SILL=4.8
VEST=(-8.951,-10.48,-.399,-7.851,2.775)
SHEET=(1.223,1.441,2.3,6.131)

# The 4F plan shows 研4204/研4205 on the north side of a cross aisle at
# the SW tip of B. Adopt the jamb between them as the setting-out origin.
JAMB=-62.74
FRONT=-11.96
TOP=3.104
RAIL=2.241
PITCH=(1.026,1.142)
DOOR=1.032
MULLIONS=[-DOOR-j*PITCH[0] for j in (3,2,1,0)]+[PITCH[1]*j for j in range(4)]+[PITCH[1]*3+DOOR]


def board(u,v,h):
    return WEST[0]+u*U[0]+v*D[0], WEST[1]+u*U[1]+v*D[1], SILL+h


def scroll_corners():
    left,base,w,h=SHEET
    for u,v,pixel in [(left,base+h,(978,198)),(left+w,base+h,(1116,173)),
                      (left+w,base,(1127,558)),(left,base,(979,558))]:
        yield (*board(u,.081,v),*pixel)


def vestibule():
    x0,y0,x1,y1,h=VEST
    for point,lo,hi in [((x1,y0),(70,854),(120,308)),((x1,y1),(588,847),(600,312)),
                        ((x0,y1),(705,680),(718,458)),(EAST,(1215,653),(1184,99)),
                        (WEST,(908,642),(914,151))]:
        yield (*point,SILL,*lo)
        yield (*point,SILL+(HEIGHT if point in (WEST,EAST) else h),*hi)
    yield (-9.44,-.335,SILL+2.998,1248,450)
    yield (-9.44,-.335,SILL+4.581,1242,338)


def seminar():
    for height,top in ((RAIL,[306,290,273,252,224,181,126,54]),
                       (0,[657,680,705,735,766,819,889]),
                       (TOP,[167,139,110,71,12])):
        for x,u,v in zip(MULLIONS,[18,86,163,258,377,562,814,1197],top):
            yield JAMB+x,FRONT,13.8+height,u,v


VISITORS={
    'scroll':dict(url=SOURCE+'#t=15',size=[1600,900],
                  guess=[4.95,-6.81,6.27,-1.563,.107,.0024,22.79],
                  weights=[9,18,26,128,104,322,1.3],
                  controls=list(vestibule()),check=dict(zip(('nw','ne','se','sw'),scroll_corners()))),
    'seminar':dict(url=SOURCE+'#t=55',size=[1600,900],
                   guess=[JAMB+4.45,FRONT-2.74,15.094,-.681,.0035,.00061,26.81],
                   weights=[18,29,41,115,130,410,1.55],controls=list(seminar()),
                   check=dict(b404=(JAMB-.52,FRONT,15.64,312,327),
                              b405=(JAMB+3.94,FRONT,15.64,1428,194),
                              handle=(JAMB+3.515,FRONT-.048,14.85,1235,559)))
}

# At 40 s the north bridge looks ENE toward an identifiable tall residence.
# Select 3F provisionally. The film itself doesn't identify the storey.
LIGHT=(11.577,68.15,9.3)
M=1.355
WINDOW=(1.615,3.083)
DESK_X=.244
DESK_STEP=2.877


def bridge_controls():
    for row,pixels in enumerate(([376,387,395,402,408,411,414,416,417,419],
                                 [10,96,150,191,222,245,260,275,290,305])):
        for i,(u,v) in enumerate(zip((299,551,735,865,958,1030,1088,1136,1176,1211),pixels)):
            yield LIGHT[0]+i*M,LIGHT[1],LIGHT[2]+WINDOW[row],u,v


def desk(i,u,v):
    return LIGHT[0]+DESK_X+.044+i*DESK_STEP,LIGHT[1]-1.444,LIGHT[2]+.013,u,v


VISITORS['studyline']=dict(
    url=SOURCE+'#t=40',size=[1600,900],
    guess=[LIGHT[0]-2.336,LIGHT[1]-4.264,LIGHT[2]+1.389,.928,-.01333,-.00166,24.78],
    weights=[12,27,52,190,153,339,1.27],controls=list(bridge_controls()),
    check=dict(front_leg=desk(0,597,834),second_leg=desk(1,986,688),
               latch=(LIGHT[0]+4.01,LIGHT[1],LIGHT[2]+2.485,851,275)))

# High wall cases, clipped piers and low aisle cases in the 185 s shot.
# Locate provisionally within 4F A. There is no readable room number.
RARE=(-48.63,65.85,13.815)
BAY=8.5
PIER=.509
CORNICE=3.058


def room(x,y,h):
    return RARE[0]+y,RARE[1]-x,RARE[2]+h


def cornices():
    for i,ends in enumerate([[(648,69,732),(756,70,736)],[(883,225,569),(938,226,573)],
                             [(974,284,513),(1006,285,519)],[(1007,311,486),(1037,310,488)]]):
        for x,(u,v,t) in zip((0.,PIER),ends):
            for h,y in ((CORNICE,v),(0,t)):
                yield (*room(x,BAY*(i+1),h),u,y)


VISITORS['mahogany']=dict(
    url=SOURCE+'#t=185',size=[1600,900],
    guess=[*room(2.246,-.373,1.565),1.40008,-.02773,-.00265,44.33],
    weights=[8,36,49,157,227,404,1.37],controls=list(cornices()),
    check=dict(near_shelf=(*room(0,7.587,0),595,768),lowest=(*room(0,5.761,0),442,867),
               desk=(*room(2.322,1.905,1.185),1204,731)))
