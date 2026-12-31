"""Continuous routes from the avenue. No open backstage or basement route."""
import crown as g
from math import cos,sin,atan2


def gallery(d,x,door):
    # From the outer corner of the front terrace to the rear stair.
    a=x+d*g.ABSCISSA
    z=[(a-2.364*d,-2.251),(a-1.373*d,-2.172),(a-.468*d,-1.836),
       (a-.043*d,-1.126)]
    z+=[(a,y) for y in (.163,2.736,5.728,10.318,13.515,16.864,22.25,26.361,
         29.651,31.636,32.532,35.29,37.956,42.573,45.283,47.221,50.079,
         52.517,55.911,57.933,61.251,67.721,73.466,75.72,78.311,80.711,82.388)]
    z+=[(a-.114*d,83.147),(a-.552*d,83.702),(a-1.135*d,83.884),
        (a-2.893*d,83.974),(door+3.342*d,83.983),(door+1.585*d,83.992),
        (door+.688*d,84.173),(door+.172*d,84.568),(door,85.285),
        (door,86.183),(door,89.625),(door,90.498),(door-.138*d,91.246),
        (door-.515*d,91.693),(door-1.226*d,91.969),(door-3.027*d,92.015)]
    return z


def lane(d,x,door):
    # Approach paths keep their original joins with the avenue apron.
    path=[(x+d*9.96,-16.125)]
    nodes=g.track(d)
    for i,(v,y,_) in enumerate(nodes):
        if y>90:break
        path.append((x+d*v,y))
        for u in (9.,15.,22.,29.,33.,38.166,42.,46.,48.,52.,56.,58.,63.,69.,75.,79.,84.,88.):
            if y<u<nodes[i+1][1]:
                path.append((x+d*g.at(d,u)[0],u))
    t=g.track(d)[-2][0]
    path.extend([(x+d*t,89.933),(x+d*t,90.662),(x+d*(t-.217),91.36),
                 (x+d*(t-.732),91.811),(x+d*(t-1.564),91.978),
                 (x+d*(t-3.107),92.012),(door,92.033)])
    return path


def join(d,x,door):
    a=x+d*g.ABSCISSA
    b=x+d*g.MIDDLE
    start,end=g.DOORS
    t,u=d*(g.GALLERY-g.ABSCISSA),d*(g.MIDDLE-g.INNER)
    # Go up a short transverse stair, follow the parapet and come down
    # another. This joins the two longer walks along the same heading.
    return [(b,53.951),(b,55.672),(b,56.732),(b-d*.151,57.431),(b-d*.495,57.791),
            (b-d*.988,start),(b-u,start),(a+t,start),(a+.844*d,start+.034),
            (a+.317*d,start+.212),(a+.051*d,start+.625),(a,start+1.292),
            (a,62.734),(a,67.217),(a,71.963),(a,end-1.298),(a+.058*d,end-.563),
            (a+.323*d,end-.176),(a+.868*d,end-.021),(a+t,end),(b-u,end),(b-d*.931,end),
            (b-d*.496,end+.117),(b-d*.164,end+.396),(b,end+1.047),(b,end+1.791)]


W,E=g.BAYS
NORTH=[(20.68,92.017),(14.238,92.025),(7.096,92.012),(-.787,92.039),(-4.512,92.006)]
# Tie this circuit to an exact node of AvenueWalk.
START=(.2,-1.77)
LOOP=([START,(1.534,-1.897),(3.842,-2.161),(8.293,-2.224),(13.326,-2.219),
       (18.012,-2.218),(23.796,-2.236),(28.887,-2.219)]
      +gallery(*E)+NORTH+gallery(*W)[::-1]
      +[(-13.633,-2.24),(-8.201,-2.235),(-4.369,-2.171),(-1.422,-1.942),START])


WALKS=[
    ("HallLoop","科学会堂 · 前庭经东阶、北门和西廊一周",1.47,LOOP),
    ("HallBanks","科学会堂 · 下层步道绕后场",1.592,lane(*E)+NORTH+lane(*W)[::-1]),
    ("HallBridge","科学会堂 · 东侧两短梯与侧门",1.134,join(*E)),
    ("HallMirror","科学会堂 · 西侧两短梯推定",1.128,join(*W)[::-1]),
]
KEYS={row[0] for row in WALKS}


def view(key,eye,ahead,level,blend):
    x,y,z=eye
    u,v=ahead
    theta=atan2(u-x,v-y)
    h=max(-.652,min(.309,level-z-.074))
    outer=key=="HallBanks"
    if key in ("HallBridge","HallMirror"):
        h=-.493 if level<z else -.212
    elif y>86:
        # Look across the loading apron while passing the two returns.
        theta-=.89*blend(y,89.8,91.8)*blend(x,24.,16.)*blend(x,-8.,1.5)
        h+=.862*blend(y,89.2,91.9)*blend(x,26.,17.)*blend(x,-10.,.7)
    elif outer:
        # Give each significant elevation a separate glance.
        f=sum(blend(y,a-8,a)*blend(y,a+8,a) for a in (8.,23.,41.,63.,78.))
        theta-=.898*f
        h+=.395+.862*f
    elif key=="HallLoop":
        f=sum(blend(y,a-6,a)*blend(y,a+6,a) for a in (7.,26.,43.,58.,74.))
        theta-=.54*f
        h+=.414*f
    return x+3*sin(theta),y+3*cos(theta),z+h
