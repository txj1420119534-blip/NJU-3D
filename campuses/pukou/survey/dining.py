"""Reconstruction grid at the west entrance to Dining Hall 15.

Orientation follows the Jinling Avenue centreline between the west gate
and the residences. The origin is the west face of the solid end panels,
midway between them at the forecourt datum. See dining_fit.py.
"""
from math import atan2,cos,sin,degrees
from east_grid import DX,DY,EAST

ANGLE=atan2(2.,281.)
C,S=cos(ANGLE),sin(ANGLE)
X,Y,Z=-618.182,-147.461,2.689
EYE=(-36.269916,-1.205008,1.585256,91.093634,-.980884,.233951)
AIR=(-35.664232,-3.19488,39.66244,-2.263622,.572603,-.007705)
HILL=(89.234041,27.967321,129.201838,205.980701,-.633102,.079786)
HALF,WALL,DEPTH,PITCH,END,COLUMN=29.358479,16.875297,51.695815,8.797219,20.518199,-4.517431
GRILLE,LATTICE,CROWN=22.567536,-6.360785,18.898775
FLIGHT,TOE,GO,RISE,JAW=3.905471,-8.973012,.349314,.151922,12.458763
GATE,FACE,VISOR,SPAN,HOOD=13.604153,-5.747235,-8.287634,8.91252,6.104446
SECOND,THIRD,CABIN,CAB_HALF,CAB_LOW,CAB_TOP=6.370961,11.042599,-2.338608,13.226893,16.867857,19.769879
SIDE_X,SIDE_Y,SIDE_END,SIDE_Z=7.675218,31.80276,45.025955,18.717379
BACK_X,BACK_Y,BACK_Z,CAP=53.850144,9.594103,17.275991,13.880752
# Inferred lateral returns, ground-floor partition and position of
# operable doors. Three flights share a landing, split by four planters.
RISERS=10
TOP=RISERS*RISE
HEAD=TOE+(RISERS-1)*GO
PLANT=.984
BANDS=[(-JAW,-FLIGHT-PLANT),(-FLIGHT,FLIGHT),(FLIGHT+PLANT,JAW)]
DOOR=-2.508
LOBBY=-3.271
PEDESTRIAN=-29.132
STREET_JOIN=PEDESTRIAN+DX
STREET=-35.10
COVERS=((-23.126,.332),(-23.701,-2.428),(-27.64,-1.46),(-25.049,-2.519),
        (-26.61,-8.94),(-24.751,-11.591),(-27.373,-13.559))


def world(x,y,z=None):
    pt=X+C*x-S*y,Y+S*x+C*y
    return pt if z is None else (*pt,Z+z)


def local(x,y):
    a,b=x-X,y-Y
    return C*a+S*b,-S*a+C*b


def campus(cam):
    x,s,z,h,p,r=cam
    u,v,k=world(x,-s,z)
    return u,-v,k,h-degrees(ANGLE),p,r


# Keep world/local/campus in the original frame of the avenue. The hall
# moves as a rigid asset to protect its stepped forecourt and interior.
def meal_world(x,y,z=None):
    return world(x+DX,y+DY,z)


def meal_local(x,y):
    u,v=local(x,y)
    return u-DX,v-DY


def meal_camera(cam):
    x,s,*tail=cam
    return campus((x+DX,s-DY,*tail))


def patches():
    # Reversed search. The exterior is superseded by the landing and
    # ground floor, then by each walking profile across the nosings.
    bottom,top=TOE-.5*GO,HEAD+.5*GO
    # Follow the forecourt to its outer edges. The two short strips
    # that meet it sit 11 mm higher in dining_garden.beds.
    a,b=EAST-DX,-5.341-DX
    out=[(PEDESTRIAN,0.,-35.648,35.302,PEDESTRIAN,0.,0.,0.),
         (a,b,35.302,40.994,a,b,.011,.011),
         (a,b,-38.881,-35.648,a,b,.011,.011),
         (HEAD,0.,-JAW,JAW,HEAD,0.,TOP,TOP),
         (0.,DEPTH,-HALF,HALF,0.,DEPTH,TOP,TOP)]
    for l,r in BANDS:out.append((bottom,top,l,r,bottom,top,0.,TOP))
    return out


META=[*meal_world(0.,0.,0.),ANGLE,patches()]


def height(x,y):
    a,b=meal_local(x,y)
    for l,r,u,v,m,n,z,h in reversed(META[-1]):
        if l<=a<=r and u<=b<=v:
            return Z+z+(h-z)*max(0.,min(1.,(a-m)/(n-m)))
    return None
