"""Planted separators and the footway on the far side of Xuefu Road."""
from math import ceil,pi,cos,sin
from random import Random
from shapely import box,union_all

from arbor import add,direction,spray,topiary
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


def plane(p,seed,shade):
    """Model the high upright forks in the two stations, with smaller twigs.

    Broad white lower stem, three pollarded scaffold branches and a higher
    secondary leader. The crown does not hang to the boom at the red light.
    """
    from court_tree import stem,blend,spray_mass
    r=Random(seed)
    outer=Random(seed+117)
    fork=(r.uniform(-.352,.33),r.uniform(-.213,.271),r.uniform(2.294,3.011))
    root=r.uniform(.219,.262)
    stem(p,r,True,root,fork)
    initial=r.uniform(-.271,.241)
    # Separate local seeds keep the overall crown stable as leaves change.
    for j in range(4):
        a=initial+j*2*pi/3+r.uniform(-.208,.187)
        radial=1. if j<3 else .167
        height=r.uniform(10.163,11.783) if j<3 else r.uniform(12.341,13.089)
        knots=[(fork[0],fork[1],fork[2]-.11)]
        for offset,h in ((1.,fork[2]+1.039),(1.741,5.096),(1.927,6.763),
                         (2.194,8.293),(1.861,9.428),(1.659,height)):
            b=a+r.uniform(-.159,.189)
            knots.append((fork[0]+offset*cos(b)*radial+r.uniform(-.223,.213),
                          fork[1]+offset*sin(b)*radial+r.uniform(-.206,.153),h))
        # The central leader goes higher at the same branching intervals.
        if j==3:
            for n in range(1,6):
                x,y,h=knots[n]
                knots[n]=(x,y,h+.38*n)
        # The central tips were high against the southern window. Keep
        # the clearance below the canopy and shorten the top internodes.
        for n,(x,y,h) in enumerate(knots):
            if h>8.45:knots[n]=(x,y,8.45+(h-8.45)*(.623 if seed==922 else .841))
        radii=(.149,.129,.109,.087,.063,.046,.018)
        for i,(u,v) in enumerate(zip(knots,knots[1:])):
            colour=r.choice(("trunk_chalk","trunk_grey","trunk_lime","trunk_ash"))
            p.tube(u,v,radii[i],colour,10-i,end=radii[i+1])
            p.oval(*v,radii[i+1]*1.12,radii[i+1]*1.17,radii[i+1]*1.45,colour,8,4)
        for n in range(20):
            i=2+n//5
            t=(n%5+.34)/5.
            start=blend(knots[i],knots[i+1],t)
            az=(n*2.39996+a+r.uniform(-.32,.32))
            spread=(.92+n/32 if n<10 else 1.27)*r.uniform(.85,1.19)
            z=max(6.718,start[2]+r.uniform(.567,1.839))
            end=(start[0]+cos(az)*spread,start[1]+sin(az)*spread,z)
            knee=add(blend(start,end,.54),direction(az+.94,.472),r.uniform(.17,.319))
            p.tube(start,knee,.052,"trunk_grey",7,end=.04)
            level=max(1,min(3,round(1.08+(z-6.)*.216+sin(a)*.34)))
            spray_mass(p,r,outer,knee,end,az,True,shade,level)


def broadleaf(c,s):
    r=Random(4614)
    # Crown envelope fitted to 1-01 back. Keep the lower stem positions.
    canopy={-21.443:.836,-16.128:.912,-3.524:.913,1.304:.869,
            4.783:.885,16.218:.913,22.339:.867}
    library=[]
    for i in range(3):
        p=c.part(GREEN,"plane"+str(i))
        plane(p,921+i,(1,0,4)[i])
        library.append(p)
    for near,row in ((False,FAR),(True,SHADE)):
        for i,x in enumerate(row):
            y=(-441.873 if near else -463.387)+r.uniform(-.122,.106)
            z=s.z(x,y)+.198
            angle=r.uniform(-.361,.42)+pi*(i%2)
            scale=r.uniform(.85,1.034) if not near else r.uniform(.864,.956)
            scale=canopy.get(x,scale)
            # Align the high open forks with the east and south booms.
            # The surveyed stem positions do not depend on crown radius.
            if x==49.519:angle,scale=-.27,1.
            if x==-9.492:angle,scale=.9643,1.08
            c.instance(library[(i+int(near))%3],x,y,z,angle,scale)
            c.obstacle(GREEN,x,y,.51,.51,z-.081,3.822)


def build(c,s):
    import frontscreen
    c.crosswalk=guide()
    c.group(STONE,"学府路 · 过街和种植岛","road","VR 1-01 / 1-12",(0.,SOUTH),
            "Kerb heights and crossing gaps estimated")
    c.group(GREEN,"学府路 · 行道树与常绿篱","veg","VR 1-01 / 1-12",(0.,SOUTH),
            "Individual stems partly estimated. Summer canopy, no species census")
    footway(c,s)
    evergreen(c,s)
    broadleaf(c,s)
    traffic_signal.build(c,s)
    frontscreen.build(c,s)
