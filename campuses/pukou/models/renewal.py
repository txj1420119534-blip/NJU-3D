"""Replaceable stage details, paired with the same diagonal seating bowl.

The April 2025 report does not identify 109 by number. Preserve the
unaltered VR alternative, including its smaller lectern and red curtains.
"""
from math import pi, sin, cos, atan2, hypot
import lecture_site as s
from lecture_site import DECK, STAGE, SCREEN, BACK, CEILING, barrier


def old(p,d):
    # 1-22_b. Screen, recess, valance, fluted stage lip and plain lectern.
    z=1.129
    p.box(0.,SCREEN-.081,z+1.496,4.227,.136,3.074,"ink")
    p.box(0.,SCREEN+.001,z+1.496,4.145,.059,2.993,"paper")
    for side in (-1,1):
        p.box(2.313*side,SCREEN-.115,z+.882,.402,.126,1.329,"algae")
        for i in range(7):
            x=side*(2.633+.081*i)
            d.cyl(x,SCREEN+.024+.051*(-1)**i,DECK,.076,4.249,
                  "poppy" if i%2 else "drape",8)
    for j in range(71):
        d.cyl(-3.109+.0892*j,SCREEN+.19,4.181,.057,.526,"poppy" if j%3 else "drape",8)
    d.box(0.,SCREEN+.105,4.479,6.41,.228,.527,"red")
    for j in range(137):
        d.box((j-68)*.061,STAGE+.015,.145,.036,.043,.268,"leather")
    x,y=-.063,STAGE-.603
    d.box(x,y,.781,1.113,.557,.834,"chalk")
    d.box(x,y,1.219,1.222,.628,.074,"metal")
    d.box(x,y+.206,1.361,1.236,.22,.243,"smoke")
    d.box(x-.151,y+.322,1.359,.022,.021,.25,"metal")
    for j in range(14):
        d.box(x-.354+j*.037,y+.286,.532,.008,.024,.102,"iron")
    d.tube((x+.099,y,1.241),(x+.051,y+.067,1.502),.014,"iron")
    d.tube((x+.051,y+.067,1.502),(x+.184,y+.108,1.602),.013,"iron")
    d.tube((x+.184,y+.108,1.602),(x+.223,y+.128,1.652),.029,"ink")


def review(p,d):
    p.box(0.,SCREEN-.113,2.889,5.312,.204,3.289,"ink")
    p.box(0.,SCREEN+.006,2.889,5.239,.057,3.205,"screen_idle")
    p.box(-3.243,SCREEN+.101,1.889,1.089,.151,1.227,"black")
    p.box(-3.243,SCREEN+.191,1.889,1.012,.056,1.164,"dark")
    p.box(-3.243,SCREEN+.145,1.209,1.133,.351,.076,"rail")
    p.box(0.,SCREEN-.136,DECK+.049,7.914,.122,.075,"leather")
    # Pale lectern on audience's right, twin displays, status panels and
    # two gooseneck microphones. No meeting contents or text are copied.
    x,y=-2.152,-5.72
    d.box(x,y,.406,1.12,.647,.086,"chrome")
    d.box(x,y,.901,1.039,.591,.906,"chalk")
    d.box(x,y+.263,1.061,1.519,.169,.564,"ivory")
    d.box(x,y,1.379,1.511,.723,.071,"maple")
    d.box(x,y+.352,.843,.621,.056,.429,"ink")
    for j in (-1,1):
        u=x+j*.347
        d.box(u,y-.116,1.528,.601,.147,.167,"ink")
        d.box(u,y-.031,1.523,.542,.046,.122,"iron")
        d.tube((u,y+.129,1.396),(u-j*.082,y+.049,1.683),.019,"iron")
        d.tube((u-j*.082,y+.049,1.683),(u-j*.174,y-.113,1.727),.014,"iron")
        d.tube((u-j*.174,y-.113,1.727),(u-j*.232,y-.168,1.741),.027,"black")


def stage(c,p,d,recent):
    wood,top=("birch","maple") if recent else ("timber","mahogany")
    panel="birch" if recent else "oak"
    # Splayed lining. Leave both aisles clear in front of the stage.
    p.block(-4.188,4.188,BACK+.119,STAGE,0.,DECK-.018,top)
    for i in range(19):
        d.box(0.,STAGE-.123-i*.231,DECK-.01,8.371,.228,.022,
              top if i%5 else ("birch" if recent else "wood"))
    barrier(c,0.,(BACK+STAGE)/2,8.377,STAGE-BACK,0.,DECK)
    barrier(c,0.,STAGE,6.426,.04,0.,DECK+.231)
    barrier(c,-2.152 if recent else -.063,-5.72 if recent else STAGE-.603,
            1.521 if recent else 1.238,.766,DECK,1.37)
    for j in range(13):
        p.box((j-6)*.626,BACK+.193,3.59,.619,.215,7.177,wood)
    for side in (-1,1):
        a,b=(side*3.849,BACK+.225),(side*5.718,-6.366)
        theta=atan2(b[1]-a[1],b[0]-a[0])
        w=hypot(b[1]-a[1],b[0]-a[0])
        with p.at(*a,0.,theta):
            for i in range(7):
                p.box((i+.5)*w/7,0.,3.078,w/7-.009,.192,6.126,panel)
            p.box(w/2,0.,6.122,w,.224,.073,wood)
        p.girder(b,(side*6.094,-6.428),0.,6.749,.208,"pearl")
        p.box(side*3.687,STAGE+.176,DECK/4,.901,.352,DECK/2,top)
        d.box(side*3.687,STAGE+.332,DECK/2,.907,.024,.015,"brass")
        d.box(side*3.687,STAGE-.027,DECK,.907,.022,.016,"brass")
        barrier(c,(a[0]+b[0])/2,(a[1]+b[1])/2,w,.193,0.,6.16,theta)
    p.box(0.,-6.256,6.774,8.063,5.143,.709,wood)
    p.box(0.,-7.729,6.393,8.08,.477,.143,"chestnut" if not recent else "maple")
    for j in range(-2,3):
        if abs(j)<2:
            d.cyl(j*2.784,-5.062,6.372,.109,.078,"chrome",12)
            d.cyl(j*2.784,-5.062,6.359,.077,.017,"beam" if j!=1 else "ink",12)
        d.cyl(j*1.704,-7.681,6.289,.09,.063,"beam",12)
    for a in range(5):
        d0=.298-.052*a
        for i in (-d0,d0):
            d.box(i,-7.171,6.398,.033,d0*2,.06,"chrome")
            d.box(0.,-7.171+i,6.398,d0*2,.033,.06,"chrome")
    (review if recent else old)(p,d)
