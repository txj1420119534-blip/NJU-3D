"""Near-side planting, braced saplings, field floodlights and service pads."""
from math import cos,sin,pi,atan2
from random import Random

from geometry import AXIS,rect,rotate,ring
from lane_frame import MAST
from plants import bulb
import lane_stand


def nanyong(s,key,label,level=0):
    return s.part('06_sport','lane_'+key,'东区运动场 | '+label,
                  theta=AXIS,tags=(33,),level=level)


def beacons(s):
    m=nanyong(s,'mast','北侧高杆')
    p=nanyong(s,'flood','高杆灯具示意')
    for i,(x,d,h) in enumerate([(*MAST,30.26),(36.21,332.481,23.086),
                                  (-52.15,329.42,23.086)]):
        y=-d
        # The first two rings are used to recover the base in lanes.py.
        a=m if i==0 else p
        a.tube('steel',(x,y,-.114),(x,y,h),.203,.124,16)
        a.cylinder('anodized',x,y,-.14,.045,.375,12)
        for j in range(6):
            u=j*pi/3
            a.cylinder('alum',x+.319*cos(u),y+.319*sin(u),.043,.109,.037,6)
        a.cylinder('gunmetal',x,y,h-.376,h+.25,.397,16)
        t=atan2(d-258.7,-4.-x)
        for k in range(2):
            z=h-.938+k*1.054
            p.box('iron',x,y,z,.177,4.27,.186,t)
            for j in range(4):
                X,Y=rotate(.264,1.041*(j-1.5),t)
                p.box('gunmetal',x+X,y+Y,z,.521,.962,.866,t)
                X,Y=rotate(.541,1.041*(j-1.5),t)
                p.box('opal',x+X,y+Y,z-.008,.095,.869,.763,t)
        for j in (-1,1):
            X,Y=rotate(0.,1.671*j,t)
            p.beam('steel',(x,y,h-1.896),(x+X,y+Y,h-.938),.09,.088)
    # V127 shows a slender dark shaft ending in sparse branch-like rings.
    # Its function, girth and distance have not been independently verified.
    q=nanyong(s,'crown','沿山路旁枝形高杆 · 形态推测',1)
    x,y=-64.907,-159.454
    q.tube('fir',(x,y,-.135),(x,y,24.689),.275,.181,12)
    rng=Random(471)
    for j in range(15):
        for i in range(3):
            h=16.636+j*.547
            a=(i/3+j*.379)*2*pi
            r=(1.846-j*.049)*rng.uniform(.812,1.196)
            X=x+r*cos(a)
            Y=y+r*sin(a)
            q.tube('iron',(x,y,h),(X,Y,h+.634),.068,.03,6)
            for k in range(5):
                bulb(q,('fir','woods','box'),x+(X-x)*(.42+k*.143),y+(Y-y)*(.42+k*.143),
                     h+.344+k*.111,.281,.311,.242,5,3,rng,.31)


def grove(s,park):
    # Loose planting belongs to the campus, so keep its supports and
    # beds out of the isolated stadium shell as well.
    m=s.part('06_sport','lane_garden','东区运动场 | 看台前草带',theta=AXIS)
    q=s.part('06_sport','lane_braces','东区运动场 | 树撑和抱箍',theta=AXIS,level=1)
    s.avoid(m,rect(36.71,-179.72,39.87,18.79))
    s.avoid(m,rect(-42.05,-180.07,29.23,18.81))
    for i,(x,d,k) in enumerate([
            (21.265,173.01,.848),(25.896,173.866,.935),(29.664,173.071,.946),
            (34.736,173.854,1.138),(45.425,173.163,1.194),(49.94,173.813,1.018),
            (50.515,180.636,1.163),(37.711,182.436,1.044),(31.8,180.414,.937),
            (53.624,186.708,1.164),(54.69,195.784,1.194),(54.375,201.302,1.027),
            (-21.452,172.419,.731),(-34.76,175.15,.943),(-40.11,176.305,1.103),
            (-46.121,174.945,.933),(-31.978,178.641,.94),(-42.334,182.463,1.134)]):
        # Keep bands within the planted verge, out of the 4.03 m path.
        A=.38+i*1.24
        park.local(m,'tree',x,-d,-.094,A,k=k,mode='sapling' if i%4!=1 else 'spec',conf=i%3)
        X,Y=rotate(.067,-.03,A) if i%4==1 else rotate(.087,.039,A)
        for j in range(3):
            a=A+2*pi*j/3
            q.tube('cedar',(x+1.013*cos(a),-d+1.013*sin(a),-.136),
                   (x+X+.162*cos(a),-d+Y+.162*sin(a),1.688*k),.051,.036,n=7)
        q.circlewall('steel',x+X,-d+Y,.185,.185,.028,1.588*k,1.693*k,n=12)
    # Round off the shrub beds. Avoid masking the view into the portico.
    for i,(x,d,r,b) in enumerate([(38.01,183.97,2.81,2.352),(50.9,176.56,3.112,1.135),
                                 (32.16,177.047,2.683,1.709),(-49.26,174.843,5.19,1.57),
                                 (-39.95,180.66,3.36,1.882),(44.985,178.23,2.23,1.036)]):
        m.prism('fir',ring(x,-d,r,b,32),-.161,-.052)
        for j in range(14):
            a=j*2.39996
            f=.22+.048*j
            park.local(m,'shrub',x+f*r*cos(a),-d+f*b*sin(a),-.05,a,
                       k=.596+.303*cos(a*2.311),conf=(2*i+j)%4,mode='spec' if i<2 else 1)
    q=nanyong(s,'walklight','低位庭院灯',1)
    for x,d in ((29.414,174.52),(35.199,183.161),(47.344,177.61),(-40.21,178.98),(-50.81,177.71)):
        q.cylinder('steel',x,-d,-.166,2.21,.036,8)
        q.box('iron',x,-d,2.26,.237,.139,.122)
        q.box('opal',x,-d,2.183,.201,.121,.042)


def build(s,park):
    lane_stand.build(s,park)
    beacons(s)
    grove(s,park)
