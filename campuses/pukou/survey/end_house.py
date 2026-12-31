"""House 25 in the dining frame. Eave, inset south roof and split gables.

The old estimate stays under residence.END25 for reproducibility. The
station tweaks are local to this check. Do not replace cameras in other
parts of the campus with them. Camera coordinates are (x, -y, z).
"""
import dining as d
import yun

# East, south, length, depth, parapet, top, gap, drop, bias, fall.
ROOF=(-61.824716,187.465651,65.181107,19.304832,21.047820,
      23.769929,2.486856,.907952,1.888655,-.034853)
STEP=1.413
SET=.041
EDGE=.381
RECESS=.09
BAYS=16
FLOOR=.981
DELTA={
    2:(2.278045,2.573467,1.436947),
    0:(-5.791143,1.719766,1.074218),
    3:(.137585,-1.240648,.440652),
    5:(.0,.0,.0),
    4:(-.129441,-2.180909,-1.381930),
    6:(-2.174083,.047992,3.677120)}
SHOTS={
    "houseHill":(2,5673,5880,1397,863,.85),
    "houseAcross":(0,3309,4948,1520,581,1.18),
    "houseSide":(5,2915,3441,890,534,1.1),
    "houseGlazing":(5,0,3484,3710,782,.49),
    "houseDistance":(4,1372,4412,2570,540,.82),
    "houseWinter":(3,5044,4836,1040,273,1.45),
    "houseTwigs":(6,2419,4292,1510,534,1.03)}


def station(i):
    return d.campus(d.HILL) if i==2 else yun.stations()[i]


def windows():
    out={}
    for name,(i,x,y,w,h,s) in SHOTS.items():
        tag,face,width,*_=yun.VIEWS[i]
        pose=station(i)
        delta=DELTA[i]
        pose=(*(q+p for q,p in zip(pose,delta)),*pose[3:])
        a,b,c,e,f=(round(s*k) for k in (width,x,y,x+w,y+h))
        if not 0<=b<e<=a or not 0<=c<f<=a:raise ValueError(name)
        out[name]=(tag,face[0],pose,a,b,c,e-b,f-c)
    return out


def grid(k,p=ROOF,n=BAYS):
    """Axis k, counted from the right when looking north."""
    return p[0]-EDGE-k*(p[2]-2*EDGE)/n


def high(p=ROOF):
    _,y,_,w,_,_,split,_,bias,_=p
    return y+w*.5+bias-.5*split


def outline(p=ROOF):
    x,y,l,w,h,top,split,drop,bias,fall=p
    a=high(p)
    return [(t,b,z) for t in (x,x-l) for b,z in (
        (y,h),(a,top),(a+split,top-drop),(y+w,h-fall))]
