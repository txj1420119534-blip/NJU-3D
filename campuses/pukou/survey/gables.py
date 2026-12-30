"""Row spacing and south eaves of blocks 1 to 11. See gables_fit.py.

These are optical estimates in the local avenue coordinate system. Camera
item 2 is south, rather than north as used for buildings. Distinguish these
stations from the local fits of the commercial street and library facades.
"""
from math import radians,sin,cos

LANE=(-292.105672,132.482073,54.362571,-12.996680,.156314,.594552)
HILLTOP=(-338.191651,225.426248,71.866815,-11.724214,.236185,.299242)
BAMBOO=(-522.597229,177.608348,135.140779,206.180119,-.370463,-.307245)
WINTER=(-292.650315,51.391615,76.401221,-16.329774,-.352500,.214444)
OCTAGON=(-168.973677,207.504052,64.755429,-6.174903,-.278505,.111633)
POSES=(LANE,HILLTOP,BAMBOO,WINTER,OCTAGON)
# Western extremity of the first south eave, in metres.
BASE={
    1:(-258.166975,-63.369047,22.746914),
    2:(-301.987081,-84.138587,22.612002),
    3:(-301.683335,-40.916544,22.615036),
    4:(-378.656738,-116.121105,20.492366),
    5:(-378.516553,-85.782282,23.737226),
    6:(-379.118725,-49.509649,24.716216),
    7:(-353.026967,-2.031931,20.037935),
    8:(-374.268982,42.185691,26.369071),
    9:(-475.422643,32.909571,26.837289),
    10:(-475.122939,66.851711,26.990760),
    11:(-473.895002,103.167364,26.159798)
}
WAYS=(89782125,89782180,89782145,89782153,89782172,89782154,
      89782148,89782142,89782147,89782156,89782134)
ANGLE=radians(-.275042)
C,S=cos(ANGLE),sin(ANGLE)
WIDTH,GAP,RUN,RISE=18.842302,3.037281,4.476376,1.365942
PITCH=WIDTH+GAP
BEND={7:(1.869062,2.160001),8:(-.152374,-2.024605)}
DROP=(-3.175280,-2.920075)


def count(i):
    return 3 if 6<=i<=8 else 2


def offset(i,j):
    if not 0<=j<count(i):raise ValueError((i,j))
    return PITCH*j,sum(BEND.get(i,())[:j]),sum(DROP[:j]) if i==8 else 0.


def world(i,u,v,z=None):
    x,y,h=BASE[i]
    xy=x+C*u-S*v,y+S*u+C*v
    return xy if z is None else (*xy,h+z)


def local(i,x,y):
    a,b,_=BASE[i]
    return C*(x-a)+S*(y-b),-S*(x-a)+C*(y-b)


def place(i,j,u,v,z=None):
    x,y,h=offset(i,j)
    return world(i,x+u,y+v,None if z is None else z+h)


def planes(i):
    return [place(i,j,u,v,z) for j in range(count(i))
            for v,z in ((0.,0.),(RUN,RISE)) for u in (0.,WIDTH)]

# North-facing return roofs. Each wing has three rows of small windows
# on the middle projection, two narrower roofs and open stairs between.
ENDS=(-1.461487,3.168565,5.301469,13.438168,15.608300,20.219683)
EAVE_Y=(8.947794,10.984060)
HIGH_Y=(5.494072,5.507320)
EAVE_Z=(-.208327,-.223502)
HIGH_Z=(.842297,1.664226)
TOWER,NORTH_HEIGHT=4.203185,20.626115
COURTS=(-453.647579,-171.061250,37.054227,-7.288544,.181145,-.063567)
GYM=(-397.300512,-140.082817,52.498024,-2.187499,-.018935,.310334)
NORTH=(*ENDS,*EAVE_Y,*HIGH_Y,*EAVE_Z,*HIGH_Z,TOWER,NORTH_HEIGHT,*COURTS,*GYM)
HIGH_ROOMS=((6,2),(8,0))


def profile(i,j,bay):
    """West and east edges, then high and low edges in (v,z) pairs."""
    k=bay%2
    more=TOWER if k and (i,j) in HIGH_ROOMS else 0.
    return (*ENDS[bay*2:bay*2+2],HIGH_Y[k],HIGH_Z[k]+more,EAVE_Y[k],EAVE_Z[k]+more)
