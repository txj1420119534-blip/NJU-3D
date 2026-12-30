"""Shuangtingyuan in local metres. Values rounded from twin_fit.py.

The local origin is on the street, positive y points into the court.
A positive local x goes towards the northwest. The ~135.95 degree
rotation is counterclockwise about Z relative to the campus frame.
"""
from math import sin,cos,radians
import well

EYE=(-291.212785,129.796824,5.714595,-133.869839,.236719,1.344697)
X,Y,Z=-294.117586,-132.11997,4.206837
ANGLE=radians(135.949906)
C,S=cos(ANGLE),sin(ANGLE)
LOW=(.293334,0.,Z,5,7.685972,.329687,.159469)
PAD=Z+LOW[3]*LOW[-1]
HIGH=(0.,6.485514,PAD,12,7.814564,.241168,.134182)
DECK=PAD+HIGH[3]*HIGH[-1]
ENTRY,PITCH,POST=12.509077,3.710535,.438705
SOFFIT,SILL,LINTEL,CROWN=(DECK+h for h in (2.788603,4.535813,6.448703,8.164325))
INNER=(0.,14.334669,DECK,15,3.145608,.273855,.162773)
MID=DECK+INNER[3]*INNER[-1]
TURN_Y=INNER[1]+(INNER[3]-1)*INNER[-2]
TURN_X=INNER[4]*.5+.016782
RETURN=(8,.275272,.163492)
UPPER=MID+RETURN[0]*RETURN[-1]


def place(u,v):
    return X+C*u-S*v,Y+S*u+C*v


def local(x,y):
    a,b=x-X,y-Y
    return C*a+S*b,C*b-S*a

# Eight nosings visible at each upper return. The last has a common
# surface with the lower edge of the side corridor.
TURN_FIRST=TURN_Y-.131232
TURN_WIDTH=1.825
SIDE_WIDTH=4.652
W,START=HIGH[4]/2,HIGH[1]
END=START+(HIGH[3]-1)*HIGH[-2]
TAIL=LOW[1]+(LOW[3]-1)*LOW[-2]
TILES=(.3655,.00852,-.1217,.1281)
PAD_EDGE=7.438
CORNER=13.814
LIP=TAIL+CORNER-PAD_EDGE
MEET=(W+(END-START)*.5**.5,END-(END-START)*.5**.5)
DIAG=(MEET[0]+SIDE_WIDTH*2**-.5,MEET[1]+SIDE_WIDTH*2**-.5)
ENTRY_HALL=(TURN_X+RETURN[0]*RETURN[1]+.645,TURN_FIRST+TURN_WIDTH*.5)


def cross(side):
    b=SIDE_WIDTH*2**-.5*.5
    return side*(MEET[0]+b),MEET[1]+b


def course():
    from laneway import LANE
    return [*LANE,(-303.08,-121.87),(-298.38,-122.91),(-294.46,-124.74),
            (-290.23,-127.363),(-285.612,-130.324),(-281.306,-132.614),
            (-276.481,-134.561),(-272.478,-136.974),(-268.693,-140.388),
            (-265.354,-143.881),(-261.581,-148.578),(-257.238,-154.217),
            (-253.577,-158.143),(-251.641,-159.523),
            (-248.43,-160.),(-242.,-160.),(-180.,-160.),(0.,-163.),(118.,-165.)]


def grade(s,level):
    import numpy as np
    # Keep the crest of the hill. The store-side level and commercial
    # lane have to meet under the first tread, including on the 8 m mesh.
    level(-335.,-277.,-152.,-118.3,Z-.118,14.26)
    level(-329.,-279.4,-160.,-149.,Z-.118,12.87)
    sy=np.clip((s.yy+190.)/32.,0.,1.)
    level(-323.,-297.,-188.238,-159.,6.535+(Z-.118-6.535)*sy,7.21)


def landing():
    l,r=-CORNER,CORNER
    return [(l,LIP),(-PAD_EDGE,TAIL),(PAD_EDGE,TAIL),(r,LIP),DIAG,MEET,(W,START),
            (-W,START),(-MEET[0],MEET[1]),(-DIAG[0],DIAG[1])]


def station(u,y,z):
    return (*place(u,y),z)


# Fitted east frontage. Access points south. Positive tread distances
# below are away from the street, in campus coordinates.
SX,SY=-286.397992,-142.447246
LOWER_W=4.631942
UPPER_W=3.858454
SEP=-145.099784
BASE,STAGE,STORE=4.344401,4.80915,6.428277
SHOP1=(SX,SY,BASE,4,LOWER_W,.309398,(STAGE-BASE)/4)
SHOP2=(SX,SEP,STAGE,14,UPPER_W,.276943,(STORE-STAGE)/14)
EAST_END=SEP-13*SHOP2[-2]
UNIT_X,UNIT_Y=-286.231,-151.701


def height(x,y):
    if abs(x-SX)<LOWER_W*.5 and UNIT_Y-1.716<y<SY+5.928:
        if y>SY:return BASE+(Z-BASE)*min(1.,(y-SY)/3.892)
        if y>SEP:return BASE+min(4,int((SY-y)/SHOP1[-2])+1)*SHOP1[-1]
        if abs(x-SX)<UPPER_W*.5:
            return STAGE+min(14,int((SEP-y)/SHOP2[-2])+1)*SHOP2[-1]
    u,v=local(x,y)
    a=abs(u)
    def climb(d,m):
        return m[2]+max(0,min(m[3],int(d/m[-2])+1))*m[-1]
    if -9.31<v<0 and a<4.5:return Z
    if 0.<=v<TAIL and abs(u-LOW[0])<=LOW[4]/2:return climb(v,LOW)
    if TAIL<=v<START and a<=PAD_EDGE-TAIL+v:return PAD
    if START<=v<END and a<=W:return climb(v-START,HIGH)
    if END<=v<INNER[1] and a<=W:return DECK
    if 3.8<a<CORNER and 3.6<v<=ENTRY:
        dist=((v-MEET[1])-(a-MEET[0]))*2**-.5
        span=((v-MEET[1])+(a-MEET[0]))*2**-.5
        if span>=0. and span<SIDE_WIDTH:
            if dist<0.:return PAD
            return climb(dist,HIGH)
    if INNER[1]<=v<TURN_Y and a<INNER[4]*.5:return climb(v-INNER[1],INNER)
    if TURN_FIRST<=v<=TURN_FIRST+TURN_WIDTH:
        if a<=TURN_X:return MID
        if a<6.:
            n,t,r=RETURN
            return MID+r*min(n,int((a-TURN_X)/t)+1)
    if ENTRY+.27<=v<TURN_FIRST and 3.708<a<5.2:return UPPER
    if v>TURN_FIRST+TURN_WIDTH:return well.grade(u,v,DECK)
    return None


def guide():
    return dict(origin=[X,Y,Z],angle=ANGLE,low=LOW,main=HIGH,inner=INNER,
                pad=PAD,deck=DECK,mid=MID,upper=UPPER,turns=RETURN,
                width=SIDE_WIDTH,corner=MEET,turn_x=TURN_X,
                turn_y=TURN_FIRST,return_width=TURN_WIDTH,tail=TAIL,
                east=[SHOP1,SHOP2],shop_x=UNIT_X,shop_y=UNIT_Y,store=STORE,
                approach=landing(),foyer=ENTRY,soffit=SOFFIT,high_y=END,pier=POST,
                garden=well.guide(),note="VR facade and measured nosings, inner turns provisional")


def path(route):
    return [place(*k) for k in route]


def upward(side):
    x,y=ENTRY_HALL
    return path([(.074,-5.771),(.06,-3.442),(.01,-.087),(0.,1.651),(-.075,4.25),
            (0.,6.226),(0.,9.419),(0.,11.38),(0.,13.91),(0.,14.55),(0.,17.88),
            (0.,y-.141),(.48*side,y),(1.413*side,y),(3.22*side,y),(side*x,y)])


def branch(side):
    a,b=cross(side)
    return path([(side*9.67,6.427),(a+side*.904,b-.904),(a,b),
                 (a-1.497*side,b+1.497),(a-2.036*side,b+2.036),
                 (4.741*side,11.143),(3.209*side,11.24),(1.56*side,11.22),
                 (0.,10.739),(0.,9.53),(0.,6.29),(0.,3.26),(.07,1.426),
                 (.07,-.242),(.31,-4.49)])


MARKET=[(SX+.04,-136.712),(SX-.144,-139.48),(SX,-142.411),(SX,-144.639),(SX,-147.83),
        (SX,EAST_END-.05),(SX,-149.661),(SX,-150.187)]
WALKS=[("TwinStore","双亭园 · 超市两跑台阶，营业待核",.998,MARKET),
       ("TwinCourt","双亭园 · 沿主阶至西上廊，内梯推定",.974,upward(1)),
       ("TwinReturn","双亭园 · 东上廊出门，内梯推定",.993,upward(-1)[::-1]),
       ("TwinBranch","双亭园 · 西侧花坛与前场",1.081,branch(1)),
       ("TwinSide","双亭园 · 由街沿至东侧铺面",1.081,branch(-1)[::-1]),
       ("TwinLoop","双亭园 · 从梯下绕内院返回（推定）",.864,path(well.chain()))]


def gaze(key,x,y,z,u,v,h,d,blend):
    a,b=local(x,y)
    # Looking out over real stairs needs a negative pitch on descent.
    if key=="TwinStore":
        h=z+.533-.417*blend(y,-146.142,-149.836)
    elif key=="TwinLoop":
        h=z+.139+.59*blend(b,19.,24.)-.832*blend(b,24.5,28.6)
    elif key=="TwinCourt":
        h=z+.551-.69*blend(b,8.467,12.312)+.423*blend(b,13.,15.77)
        # Turn into the open courtyard at the head of the upper landing.
        end=blend(a,.801,3.961)*blend(b,16.,18.)
        tx,ty=place(2.653,23.816)
        u+=end*(tx-u)
        v+=end*(ty-v)
        h+=end*(UPPER-.417-h)
    elif key in ("TwinReturn","TwinBranch"):
        h=z-.436-.861*blend(b,6.34,10.351)*blend(b,14.385,11.127)
        if key=="TwinReturn":
            h-=.87*blend(b,12.859,16.413)
        else:h+=.588*blend(d,5.216,1.)
    else:h=z+.698-.981*blend(b,7.21,10.)
    return u,v,h
