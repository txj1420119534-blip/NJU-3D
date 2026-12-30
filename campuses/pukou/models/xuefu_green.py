"""Planted separators and the footway on the far side of Xuefu Road."""
from math import ceil,pi
from random import Random
from shapely import box,union_all

from arbor import spray,topiary
from ribbons import cover
from xuefu import GAPS,SOUTH
import traffic_signal
from crosswalk import guide,WALK_Y

STONE="xuefuVerge"
GREEN="xuefuShade"
BANDS=((-87.421,GAPS[0][0]),(GAPS[0][1],GAPS[1][0]),
       (GAPS[1][1],57.471),(72.323,87.451))
NEAR=((-87.611,-45.958),(46.156,87.527))
# The positions in front of the gate were read from the gate panorama.
# Extend the same approximate spacing beyond the edge of the image.
FAR=(-84.39,-77.31,-73.04,-63.49,-58.68,-50.27,-37.446,-32.27,
     -21.443,-16.128,-9.492,-3.524,1.304,4.783,16.218,22.339,29.203,
     37.451,49.519,56.159,74.071,81.331)
SHADE=(-84.14,-77.58,-69.041,-60.827,-53.64,
       48.215,54.332,61.16,68.145,75.373,82.552)


def island(c,s,left,right,bottom,top,radius):
    # Rounded ends and both kerb faces follow the actual 3-D road mesh.
    shape=box(left+radius,bottom+radius,right-radius,top-radius).buffer(radius,quad_segs=5)
    inner=shape.buffer(-.175)
    cover(s,c.part(STONE,"curb"),shape.difference(inner),"stone",.248)
    cover(s,c.part(STONE,"beds"),inner,"soil",.206)
    x=(left+right)*.5
    y=(bottom+top)*.5
    c.obstacle(STONE,x,y,right-left,top-bottom,s.z(x,y)+.027,.804)
    s.reserve.append(shape)


def footway(c,s):
    # Leave the two crossing slots and Gaoke 5th Road open. Walkways
    # need exact support below the pedestrian probes at both resolutions.
    ribbons=[box(a,WALK_Y-2.148,b,-464.533) for a,b in ((-87.47,57.691),(72.54,87.613))]
    for a,b in GAPS:ribbons.append(box(a-.042,-465.27,b+.042,SOUTH+.113))
    walk=union_all(ribbons)
    cover(s,s.paths,walk,"light_walk",.084)
    s.reserve.append(walk)
    for a,b in BANDS:island(c,s,a,b,SOUTH-3.624,SOUTH-.028,.692)
    for a,b in NEAR:island(c,s,a,b,-443.218,-441.132,.854)


def clipped(p,r):
    # A compact repeated section. Ridges and leaves remain separate mesh
    # surfaces. The sides of the hedge extend below the top layer of soil.
    section=((-1.,-.143),(-.98,.388),(-.744,.499),(-.41,.54),
             (.512,.538),(.881,.498),(1.,.344),(.96,-.149))
    last=None
    for i in range(17):
        u=(i-8)*.12521
        ring=[]
        for j,(v,w) in enumerate(section):
            q=(u,v*.363+r.uniform(-.03,.03),w+r.uniform(-.037,.036))
            ring.append(q)
            if 1<=j<=6:
                for k in range(2):
                    a=pi*.5*(1 if v>=0. else -1)
                    spray(p,r,q,a+r.uniform(-1.,1.),r.choice((1,2,2,3)),4,.112)
        if last:
            for j in range(1,len(section)):
                p.panel([last[j-1],ring[j-1],ring[j],last[j]],
                        r.choice(("leaf4_1","hedge","leaf0_1","leaf4_2")))
        else:p.panel(ring,"hedge")
        last=ring
    p.panel(last[::-1],"hedge")


def evergreen(c,s):
    r=Random(461907)
    hedge=c.part(GREEN,"clipped")
    clipped(hedge,r)
    # The south slot at the gateway carries a deliberately low, continuous
    # evergreen ribbon. Split at each opening, including Gaoke 5th Road.
    for a,b in BANDS+NEAR:
        south=(a,b) in BANDS
        y=SOUTH-.714 if south else -442.644
        n=ceil((b-a-.967)/2.04)
        pitch=(b-a-.967)/n
        for j in range(n):
            x=a+.4835+(j+.5)*pitch
            if any(abs(x-u)<1.17 and abs(y-v)<.84 for _,u,v,*_ in traffic_signal.HEADS):
                continue
            c.instance(hedge,x,y,s.z(x,y)+.202,pi*(j%2),pitch*.504)
    t=c.part(GREEN,"clumps")
    topiary(t,r,4)
    for i,x in enumerate((-82.719,-60.917,-53.396,-35.017,-23.862,-18.42,-7.949,
                          -1.328,7.169,13.829,18.514,25.468,33.028,46.611,77.706)):
        y=SOUTH-2.249
        c.instance(t,x,y,s.z(x,y)+.202,i*2.399,.537+(i%5)*.069)


def broadleaf(c,s):
    from north_wood import high
    r=Random(4614)
    library=[]
    for i in range(3):
        p=c.part(GREEN,"plane"+str(i))
        high(p,Random(921+i),(1,4,2)[i],(.752,.824,.718)[i])
        # Lower forks and rounded pollarded crowns. Preserve the flared
        # trunk foot and a broad overhead band in the road's direction.
        top=max(z for x,y,z in p.vertices)
        for j,(x,y,z) in enumerate(p.vertices):
            w=max(0.,min(1.,(z-1.12)/3.24))
            h=z if z<=1.12 else 1.12+(z-1.12)*(13.848-1.12)/(top-1.12)
            p.vertices[j]=(x*(.891-.122*w),y*(.891-.183*w),float(h))
        library.append(p)
    for near,row in ((False,FAR),(True,SHADE)):
        for i,x in enumerate(row):
            y=(-441.873 if near else -463.387)+r.uniform(-.122,.106)
            z=s.z(x,y)+.198
            angle=r.uniform(-.361,.42)+pi*(i%2)
            scale=r.uniform(.85,1.034) if not near else r.uniform(.864,.956)
            c.instance(library[(i+int(near))%3],x,y,z,angle,scale)
            c.obstacle(GREEN,x,y,.51,.51,z-.081,3.822)


def build(c,s):
    c.crosswalk=guide()
    c.group(STONE,"学府路 · 过街和种植岛","road","VR 1-01 / 1-12",(0.,SOUTH),
            "Kerb heights and crossing gaps estimated")
    c.group(GREEN,"学府路 · 行道树与常绿篱","veg","VR 1-01 / 1-12",(0.,SOUTH),
            "Individual stems partly estimated. Summer canopy, no species census")
    footway(c,s)
    evergreen(c,s)
    broadleaf(c,s)
    traffic_signal.build(c,s)
