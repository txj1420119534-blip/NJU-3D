"""Yun Lake residences 26–29, local metric estimates, not an as-built survey.

The origin of each roof is at its east end. Local x increases eastward
(the building occupies negative x), y northward, z vertically. This is
the pre-rotation avenue frame used by adjacent buildings and ground.
"""
from math import cos,sin,radians
import yun_wood

NUMBERS=(26,27,28,29)
GRID=(-659.748024,155.996013,-.223733,50.305685,58.372183,38.57455,.093358,
      24.905316,5.747503,3.437779)
DELTA=(-3.13239,.401722,2.837409,7.471931,-6.562727)
DORMERS=(8.151026,15.43896,-.086984)
ROTATIONS=(
    (-.031691,-.024293,.074339),
    (-.045332,.009364,.000438),
    (.057261,.057117,-.020729),
    (.09088,-.199923,.269731),
    (.159591,-1.200513,.031495),
    (.250238,-.715762,.010062))
X,Y,ANGLE,LENGTH,PITCH,SPACING,SHIFT,RIDGE,SOUTH,DROP=GRID
AZ=radians(ANGLE)
EAVE=RIDGE-DROP
FIRST,PERIOD,RECESS=DORMERS

# name, orientation, full cube edge, crop upper-left, scale. Retain the
# measured pixel frames. The final render crops round to the nearest pixel.
VIEWS=(
    ("3-05","left",8448,5153,5023,1.1,892,651),
    ("3-13","front",8704,0,4783,.72,1894,598),
    ("2-17","right",8704,6285,5439,.56,2419,1327),
    ("2-20","front",8704,5120,4476,.83,1536,602),
    ("2-06","front",8448,2651,4352,.55,2351,797),
    ("3-04","front",8448,3556,3851,.9,1472,398),
    ("3-11","left",8704,4233,4372,.77,1532,370))
NAMES=("yunGables","yunSoutheast","yunHill","yunWinter","yunFarthest","yunAttic","yunEast")

# Additional crops with the same orientations. Store index, raw origin,
# width, height and scale in this order.
OUTER={
    yun_wood.NAME:yun_wood.CROP,
    "yunShoal":(2,6579,5935,1611,914,.8),
    "yunWest":(2,4980,5535,2318,1045,.59),
    "yunMirror":(0,4290,4920,1211,697,.90),
    "yunWinterField":(2,6324,5235,2380,678,.65),
    "yunField":(0,5233,5078,3048,671,.56),
    "yunNorth":(1,52,4499,2917,913,.5),
    "yunHut":(2,7605,6031,1080,706,1.),
    "yunBlue":(2,8103,6260,488,398,1.92),
    "yunParking":(0,5378,5234,645,471,1.60),
    "yunShuttle":(5,4118,4219,1251,446,.95),
    "yunJunction":(2,7252,6079,1428,1169,.72),
}


def place(q,number,t=0.,v=0.):
    x,y,az,l,pitch,span,stagger=q[:7]
    a=radians(az)
    u=t-(number%2)*pitch+(number>=28)*stagger
    n=v+span*(number>=28)
    return x+cos(a)*u-sin(a)*n,y+sin(a)*u+cos(a)*n


def world(number,x=0.,y=0.):
    return place(GRID,number,x,y)


def window(number,index):
    """Piers of the three paired dormers, from east to west."""
    if number%2==0:return -FIRST-index*PERIOD
    return -LENGTH+FIRST+(2-index)*PERIOD


def stations():
    import clinic,dining,residence
    c=list(clinic.sensor_cameras())
    return (c[0],c[3],c[4],dining.campus(residence.WINTER),
            dining.campus(dining.AIR),dining.campus(residence.DRONE),c[1])


def corrected(i,pose):
    x,s,z,*a=pose
    if i==6:return pose
    u,v=DELTA[:2] if i<3 else DELTA[2:4]
    if i==5:v+=DELTA[4]
    return x+u,s-v,z,*(k+r for k,r in zip(a,ROTATIONS[i]))


def windows():
    result={}
    station=stations()
    for name,(i,x,y,w,h,s) in OUTER.items():
        ref,face,side,*_=VIEWS[i]
        a,b,c,d,e=(round(s*k) for k in (side,x,y,x+w,y+h))
        if not (0<=b<d<=a and 0<=c<e<=a):raise ValueError((name,d,e))
        result[name]=(ref,face[0],corrected(i,station[i]),a,b,c,d-b,e-c)
    for i,(name,view,pose) in enumerate(zip(NAMES,VIEWS,stations())):
        reference,face,width,x,y,scale,w,h=view
        # Round both endpoints. At the edge of 2-17, separately rounding
        # origin and width would extend the last column outside the cube.
        edge,left,top,r,b=(round(value*scale) for value in (width,x,y,x+w,y+h))
        dims=edge,left,top,r-left,b-top
        if not (0<=left<r<=edge and 0<=top<b<=edge):raise ValueError((name,dims))
        result[name]=(reference,face[0],corrected(i,pose),*dims)
    # Additional fixed views of the 3D model, no matching photograph.
    for name,x,y,z,heading,elevation in (
        ("yunLake",-712.8,79.8,7.1,.0,4.86),
        ("yunCourt",-646.8,175.37,4.515,-91.8,11.3),
        ("yunLane",-714.34,180.36,4.633,179.84,10.287),
        ("yunRear",-715.81,267.94,26.85,177.41,-10.87),
        ("yunRoad",-645.6,139.52,4.332,-49.3,15.3),
        ("yunWalk",-708.41,145.68,4.387,-100.36,4.85),
        ("yunCorner",-784.51,212.26,5.213,58.4,2.1),
        ("yunPorch",-663.58,172.67,4.516,21.79,4.07),
        ("yunLift",-596.55,346.74,198.07,-139.47,-51.2),
        ("yunEntry",-695.27,175.42,4.516,137.51,5.41),
        ("yunAir",-680.18,124.14,137.65,-38.38,-63.41)):
        result[name]=("model","f",(x,-y,z,heading,elevation,0.),896,0,196,896,504)
    return result

# Reconstructed roof details. Number and pitch visible in 2-06 and 3-04.
# Heights and depths estimated. Rear terrace hidden in most views.
BROAD=8.352
SMALL=1.214
BACK=5.394
EAST=-.245
WEST=-LENGTH+.245
GARDEN=-SOUTH+.251
GABLE=1.973
WELL=1.276
FINISH=3.095
HEIGHT=(EAVE-.155-FINISH)/6


def openings(number):
    """Yield roof apertures from west to east in the local roof frame.

    Within each strip u is the local x of the centreline. The 26/28
    eaves have one small aperture on the east and two on the west.
    A small dormer meets the tiles about a metre above the eave.
    """
    centres=sorted(window(number,k) for k in range(3))
    spans=[(x-BROAD/2,x+BROAD/2) for x in centres]
    start=-LENGTH
    for end,nxt in spans+[(0.,None)]:
        n=1 if end-start<5.19 else 2
        step=(end-start)/n
        for k in range(n):
            yield start+step*(k+.5),SMALL,1.046,2.256
        if nxt is None:return
        yield (end+nxt)/2,BROAD,0.,2.848
        start=nxt


def slope(z):
    return -SOUTH+z*(SOUTH/DROP)


def profile(x):
    return EAVE+DROP*(1.+x/SOUTH)


def facade(number):
    """South elevation, ordered west to east.

    Each tuple is (left, right) of a paired bay. The outer end bay
    of the pair has one light and a service stack. The remaining bays
    have two lights around the service stack. The rhythms are mirrored.
    """
    for x,w,z,t in openings(number):
        if w!=BROAD:continue
        yield x-w/2,x+w/2


def bays(number):
    edge=WEST
    for a,b in facade(number):
        yield edge,a,False
        yield a,b,True
        edge=b
    yield edge,EAST,False


def entry(number):
    return window(number,1)
