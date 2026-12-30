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

# Heights derived from the small windows and the stack of AC supports
# on the south wall. The fourth block is one level shorter. Floors
# measured relative to first-floor finish, not to the varying terrain.
LEVELS=(0,6,6,6,5,6,6,6,6,6,6,6)
# Preserve the independently checked plinth and change the apron above
# the final storey when fitting the measured window pitch.
WINDOWS={4:(4.139770,8.601754,10.396314,14.821191,1.139234,.692173,3.182981,1.745105,.378383),
         5:(4.184927,8.578835,10.403379,14.724217,1.095407,1.072672,3.216861)}
STOREY=(0.,3.292,3.298,3.288,WINDOWS[4][6],WINDOWS[5][6],3.322,3.201,3.293,3.323,3.327,3.329)
FRIEZE=(0.,.556,.598,.557,.613095,.951834,.498,.516,.466,.451,.455,.452)
SINGLE=(9,10)


def windows(i):
    """Left and right limits, outer wall depth and first course height."""
    if i in WINDOWS:return WINDOWS[i][:6]
    return (4.157,8.585,10.411,14.798,1.176,.922)


def projection(i,n):
    x=windows(i)
    return ((x[2*n]+x[2*n+1])*.5,x[2*n+1]-x[2*n],x[4],x[5])


def height(i):
    return LEVELS[i]*STOREY[i]+FRIEZE[i]


def plinth(i,j=0):
    return BASE[i][2]+offset(i,j)[2]-height(i)


def depth(i,j):
    # The east ends stand above the lane past Lixing. Continue the
    # foundation down the bank without moving the measured eaves.
    if 9<=i<=11 and j==1:return {9:2.814,10:2.834,11:5.193}[i]
    return 3.834 if i==8 and j<2 else 1.754


def south_cut(s):
    """Keep the crown of Yuying Rd and lower the bank by the fourth block.

    The ground falls away from the blue fence. Avoid a smooth influence
    across the entire first storey as the street crosses the old DEM.
    """
    import numpy as np
    x,y=s.xx,s.yy
    k=(x>=-394.)&(x<=-327.)&(y>=-123.98)&(y<=-96.)
    u,v=x[k],y[k]
    blend=lambda q:np.clip(q,0.,1.)
    w=blend((u+393.)/10.32)*blend((-u-327.)/7.)*blend((-v-96.)/5.12)
    # A grid cell spans most of the roadside bank at the east end.
    start=np.interp(u,[-394.,-370.,-356.,-350.,-338.],[-123.,-123.95,-122.9,-120.,-120.])
    w*=blend((v-start)/4.)
    z=plinth(4)-.412-.824*blend((u+364.)/13.8)*blend(1.-abs(v+116.)/4.)
    s.zz[k]+=w*(z-s.zz[k])
    if s.step==8:
        # On the 8 m preview there is no intervening -116 m grid line.
        # Share the cut between the two adjacent nodes under the east wing.
        mask=blend((u+361.41)/9.14)*blend((-u-328.31)/7.1)
        s.zz[k]-=mask*(.958*blend(1.-abs(v+120.)/8.)+.731*blend(1.-abs(v+112.)/8.))


def grade(s):
    """Soft terraces for single units on the north slope."""
    import numpy as np
    from scipy.interpolate import PchipInterpolator
    from numpy import clip
    def soft(t):
        q=clip(t,0.,1.)
        return q*q*(3.-2.*q)
    # Avoid modifying the measured faces of the street or training squares.
    x,y=s.xx,s.yy
    incoming=soft((y+119.99)/5.23)*soft((-x-207.)/8.8)*soft((x+489.)/9.18)
    incoming*=soft((124.54-y)/6.3)
    old=s.zz.copy()
    for i in range(1,12):
        u,v=local(i,x,y)
        bounds=[offset(i,n) for n in range(count(i))]
        west=-2.65
        east=bounds[-1][0]+WIDTH+2.64
        ay=min(q[1] for q in bounds)-3.01
        by=max(q[1] for q in bounds)+13.23
        d=np.hypot(np.maximum(np.maximum(west-u,0.),u-east),
                   np.maximum(np.maximum(ay-v,0.),v-by))
        w=soft(1.-d/(13.7 if i in (7,8) else 9.6))
        high=plinth(i)-.412
        if i==8:
            right=(35.417,41.63) if s.step==8 else (36.5,43.53)
            step=PchipInterpolator([4.,14.6,21.67,*right,60.],
                               np.repeat([plinth(8,j)-.41 for j in range(3)],2))
            high=step(clip(u,4.,60.))
        s.zz+=w*(high-s.zz)
    s.zz[:]=old+incoming*(s.zz-old)


WALKS=[("GableLane","生活区 · 六舍北侧经七舍到思源西",1.237,[
    (-379.665,-22.099),(-363.,-22.126),(-352.073,-22.741),(-343.175,-22.538),
    (-334.938,-21.673),(-317.827,-18.787),(-309.471,-15.686),(-303.337,-12.812),
    (-294.836,-7.813),(-287.471,-3.872),(-280.458,.788),(-276.514,3.272),
    (-276.316,5.289),(-279.031,9.434),(-280.8,15.091),(-281.29,21.335)]),
    ("GableBend","生活区 · 从育英路转入二舍北径",1.22,[
    (-275.32,-121.167),(-272.531,-117.993),(-265.307,-113.08),(-261.388,-109.231),
    (-257.787,-103.414),(-256.319,-96.737),(-255.322,-82.418),(-255.806,-76.892),
    (-256.953,-72.33),(-258.072,-69.627),(-260.3,-66.423),(-263.71,-64.12),
    (-270.61,-63.546),(-286.11,-63.091),(-299.199,-63.262),(-308.676,-63.35)])]


def gaze(key,x,y,z,u,v,h,d,blend):
    if key=="GableBend":
        look=blend(d,18.,25.)*blend(d,42.,34.)
        return u+look*(-269.797-u),v+look*(-80.102-v),h+look*5.78
    look=blend(x,-370.,-353.)*(1.-blend(x,-331.,-315.))
    across=blend(x,-320.,-310.)*(1.-blend(x,-293.,-280.))
    u+=look*(-338.7-u)+across*(-286.141-u)
    v+=look*(-42.22-v)+across*(-31.419-v)
    return u,v,h+.089+look*5.65+across*6.23
