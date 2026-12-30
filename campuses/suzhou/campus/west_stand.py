"""Five openings, broad exposed terraces and a short-span roof at #32."""
from math import pi
from geometry import rect
from stand_frame import (FIELD,FRONT,BACK,SPAN,DECK,HEAD,END,SETBACK,TUNNELS,
                         AISLE,REAR_Y,STAIRS,COVER,REAR,LENGTH,TOP,STRIP,HALF)

FLOOR=.011
RISE=DECK-FLOOR
TREAD=(FRONT-BACK)/10.
SKIN=.116


def row(p,a,b):
    width=b-a
    seats=max(1,round(width/.604))
    p.stair('step',FRONT,(a+b)*.5,FLOOR,FRONT-BACK,width,RISE,10,pi)
    for j in range(10):
        x=FRONT-(j+.316)*TREAD
        z=FLOOR+(j+1)*RISE/10
        for k in range(seats):
            y=a+width*(k+.5)/seats
            tone=('shell','mist','step','step','cloud','step')[(5*k+3*j+(j+k)//9)%6]
            p.box(tone,x,y,z-.176,.459,width/seats-.015,.416)
            p.box('base',x+.161,y,z+.017,.073,width/seats-.039,.041)
        p.box('limestone',x+.236,(a+b)*.5,z-.324,.031,width-.012,.046)


def portal(p,y,w):
    central=y==0.
    f=FRONT if central else FRONT-SETBACK
    a=y-w/2
    b=y+w/2
    # The centre gate is a single rectilinear opening. The side mouths
    # sit back under two diagonal edge walls and the last terraces.
    for sign in (-1,1):
        edge=y+sign*(w+SKIN)*.5
        aisle=edge+sign*(AISLE+SKIN)*.5
        p.stair('step',FRONT,aisle,FLOOR,FRONT-BACK,AISLE,RISE,20,pi)
        if central:
            p.box('cloud',(BACK+f)/2,edge,(HEAD+.93)*.5,f-BACK,SKIN,HEAD+.93)
            p.box('limestone',FRONT-.063,edge+.116*sign,1.594,.38,.264,3.186)
            p.box('alabaster',FRONT+.041,edge,1.231,.163,.145,2.462)
        else:
            p.box('ivory',(BACK+f)*.5,edge,HEAD*.5,f-BACK,SKIN,HEAD)
            p.box('step',FRONT-SETBACK/2,edge,.514,SETBACK,SKIN,1.052)
            p.beam('cloud',(FRONT,edge,.994),(f,edge,HEAD+.128),SKIN,.197)
            p.inclined('ivory',[(FRONT,edge-.092),(FRONT,edge+.092),
                       (f,edge+.092),(f,edge-.092)],
                       [.979,.979,HEAD+.118,HEAD+.118],1.581)
            p.beam('step',(f,edge,HEAD+.087),(BACK,edge,DECK+.712),.186,.17)
        for i in range(3):
            p.box('opal',f-.787-i*2.5,edge-sign*.537,HEAD-.033,1.174,.121,.055)
    p.slab('ivory',BACK,a,f,b,HEAD,HEAD+.192)
    if central:
        p.slab('alabaster',FRONT-.26,a-.313,FRONT+.112,b+.313,HEAD,HEAD+.961)
        p.slab('cloud',BACK,a,FRONT-.185,b,HEAD+.126,HEAD+.961)
        p.rail((FRONT-.164,a,HEAD+.961),(FRONT-.164,b,HEAD+.961),.996,1.061,'alum',True)
        p.stair('step',FRONT-4.338,y,HEAD+.961,FRONT-BACK-4.338,w,
                DECK-HEAD-.961,4,pi,thick=.303)
    else:
        p.slab('cloud',f-.224,a-.16,f+.069,b+.16,HEAD,HEAD+.183)
        p.stair('step',f-.296,y,HEAD+.192,f-BACK-.296,w,DECK-HEAD-.192,8,pi,thick=.246)
        p.rail((f-.452,a,HEAD+.294),(f-.452,b,HEAD+.294),1.064,1.135,'alum',True)


def apron(p):
    # A 57 mm change of level between the tunnel and the outside lane.
    p.slab('stone',-79.5,-SPAN-.77,-47.766,SPAN+.77,-.233,FLOOR)
    p.slab('walk',-78.81,-7.56,-47.766,7.56,.007,.017)
    for sign in (-1,1):
        p.slab('stone',-47.766,sign*5.12,-46.68,sign*(SPAN+.77),-.233,FLOOR)
        p.slab('walk',-47.766,sign*5.12,-46.73,sign*7.56,.007,.017)
    p.inclined('walk',[(-47.766,-5.12),(-46.426,-5.12),(-46.426,5.12),
                       (-47.766,5.12)],[.017,-.04,-.04,.017],.123)
    # Two end parapets, left clear of the backs of the tunnel stairs.
    for sign in (-1,1):
        y=sign*SPAN
        p.inclined('limestone',[(FRONT,y),(BACK,y),(BACK,y+.27*sign),(FRONT,y+.27*sign)],
                   [END,DECK+END,DECK+END,END],.931)
        p.beam('ivory',(FRONT,y,.983),(BACK,y,DECK+END),.391,.087)
        p.box('limestone',(BACK+REAR)*.5,y,(DECK+END)*.5,BACK-REAR,.281,DECK+END)
        for i in range(10):
            x=FRONT-TREAD*(i+.5)
            z=RISE*(i+1)/10
            p.box('limestone',x,y+sign*.123,z*.5,TREAD,.269,z+.012)


def promenade(s,p,park):
    p.slab('step',REAR,-SPAN,BACK,SPAN,DECK-.384,DECK)
    p.rail((REAR+.051,-STRIP+HALF,DECK),(REAR+.051,STRIP-HALF,DECK),
           1.144,1.28,'alum',True)
    for sign in (-1,1):
        u=sign*REAR_Y
        p.rail((REAR+.051,sign*(STRIP+HALF),DECK),(REAR+.051,sign*(REAR_Y-1.48),DECK),
               1.144,1.28,'alum',True)
        p.rail((REAR+.051,u+sign*1.48,DECK),(REAR+.051,sign*SPAN,DECK),1.144,1.3,'alum',True)
        p.stair('step',REAR-STAIRS,u,FLOOR,STAIRS,2.93,RISE,24,0.,'alabaster')
        for hand in (-1,1):
            v=u+1.423*hand
            p.rail((REAR-STAIRS,v,FLOOR+.166),(REAR,v,DECK),1.03,1.171,'pearl',True)
        for j in range(6):
            y=sign*(8.372+j*9.217)
            p.box('limestone',REAR+1.917,y,(DECK-.361)*.5,.391,.486,DECK-.361)
            p.box('ivory',REAR+1.917,y,DECK-.524,.611,.689,.293)
        for j in range(5):
            y=sign*(8.5+j*9.12)
            park.local(p,'human',-65.57,y,.014,j*.67,conf=j%7)
        for j in (13.47,29.36):
            assert min(abs(sign*j-y)-w/2 for y,w in TUNNELS)>2.
            park.local(p,'seated',FRONT-2.26*TREAD,sign*j,FLOOR+.2*RISE,.037*sign,
                       k=.921,conf=int(j)%5)
    for y in (-45.,-28.47,-10.,12.02,29.,47.):
        p.box('stone',-67.8,y,.28,1.79,5.01,.534)
        p.box('fern',-67.8,y,.512,1.614,4.881,.159)
        for j in (-1,0,1):
            park.local(p,'shrub',-67.8,y+1.484*j,.621,.5*y,k=.81,conf=j+2,mode=1)


def canopy(s):
    p=s.site('06_sport','west_stand_roof','西区运动场 | 后廊雨篷',*FIELD,tags=(32,))
    p.slab('pearl',REAR,-LENGTH,COVER,LENGTH,TOP-.181,TOP)
    p.slab('cloud',REAR+.125,-LENGTH+.128,COVER-.195,LENGTH-.128,TOP-.247,TOP-.171)
    p.slab('alum',REAR,-LENGTH,REAR+.185,LENGTH,TOP-.212,TOP+.04)
    p.slab('white',COVER-.152,-LENGTH,COVER,LENGTH,TOP-.227,TOP+.017)
    for j in range(53):
        y=(j-26)*2*LENGTH/53
        p.box('alloy',COVER-.231,y,TOP-.131,.097,.261,.188)
        p.slab('steel',REAR+.207,y-.026,COVER-.272,y+.021,TOP,TOP+.038)
        p.slab('opal',REAR+.859,y-.049,COVER-.551,y+.042,TOP-.283,TOP-.242)
    for sign in (-1,1):
        for j in range(6):
            y=sign*(8.372+j*9.217)
            x=REAR+1.917
            p.cylinder('pearl',x,y,DECK-.021,TOP-.232,.172,16)
            p.cylinder('alum',x,y,DECK-.019,DECK+.224,.217,16)
            p.beam('ivory',(REAR+.18,y,TOP-.347),(COVER-.13,y,TOP-.341),.187,.27)
            p.beam('pearl',(x,y,TOP-1.103),(COVER-1.541,y,TOP-.414),.137,.168)
            p.beam('alum',(x,y,TOP-.989),(REAR+.25,y,TOP-.381),.099,.107)
        y=sign*(LENGTH-2.751)
        for x in [REAR+.443,COVER-.809]:
            p.cylinder('steel',x,y,-.092,TOP-.238,.176,16)
    # The middle span faces the upper entrance on the opposite wing.
    p.slab('ivory',REAR,-10.02,COVER,10.02,TOP-.387,TOP-.224)
    for j in range(12):
        v=(j-5.5)*1.6
        p.slab('opal',REAR+.6,v-.053,COVER-.274,v+.054,TOP-.422,TOP-.375)


def build(s,park):
    p=s.site('06_sport','west_tribune','西区运动场 | 五洞看台与后排步道',*FIELD,tags=(32,))
    s.meta['west_portals']=[dict(axis=y,width=w,soffit=HEAD) for y,w in TUNNELS]
    s.avoid(p,rect(-60.84,0,30.18,2*SPAN+.944))
    apron(p)
    start=-SPAN
    for y,w in TUNNELS:
        space=w*.5+AISLE+SKIN+.006
        row(p,start,y-space)
        portal(p,y,w)
        start=y+space
    row(p,start,SPAN)
    promenade(s,p,park)
    canopy(s)
