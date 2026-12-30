"""Inferred public circulation behind the red half-landings. No room plan."""
from math import pi
from facade import glazed
from four_frame import (W,ST,END,B,B2,BX,AR,A,E,H,part)
from four import FLOORS,LAND,MID,TONE,LEVELS,cover,PALE

HALL=19.429
DOOR=HALL+2.078
LEFT=ST+2.134
RIGHT=LEFT+4.39
OUT,IN=1.514,3.714
EDGE=RIGHT+2.266
X=120.632
START=16.57
FINISH=96.41


def stairs(p):
    """Folded stair runs, half-landings and balustrades are separate solids."""
    top=FLOORS[-1]
    p.slab('marl',ST,4.849,EDGE,5.064,.015,LAND)
    p.slab('marl',ST,4.849,EDGE,5.064,MID,E-.174)
    p.slab('ink',EDGE-.08,.054,EDGE+.169,4.954,.031,E-.427)
    for i,(z,t) in enumerate(LEVELS[:4]):
        n=(t-z)*.5
        p.stair('step',LEFT,OUT,z,RIGHT-LEFT,2.141,n,15,0.,'lab_rose',.247)
        p.stair('step',RIGHT,IN,z+n,RIGHT-LEFT,2.141,n,15,pi,'lab_rose',.247)
        p.slab('lab_base',RIGHT-.037,.414,EDGE-.067,4.916,z+n-.281,z+n-.036)
        p.slab('step',RIGHT-.024,.411,EDGE-.057,4.916,z+n-.04,z+n)
        p.slab('step',ST-.05,.383,LEFT+.046,4.888,t-.317,t)
        for y in (OUT-1.031,OUT+1.021):
            p.rail((LEFT,y,z+.146),(RIGHT,y,z+n+.044),1.125,1.04,'lab_base',True)
        for y in (IN-.973,IN+1.012):
            p.rail((RIGHT,y,z+n+.146),(LEFT,y,t+.045),1.125,1.04,'lab_base',True)
        for y in (.461,4.821):
            p.rail((RIGHT-.053,y,z+n),(EDGE-.182,y,z+n),1.146,1.14,'rush')
        if i!=0:
            p.wall('marl',(ST+1.977,4.92),(ST+1.977,5.067),t,t+.416,.271)
    # The broad projections alternate with the shorter red boxes. Do not
    # infer a continuous balcony in front of the ground-level passage.
    for i,h in enumerate(FLOORS[1:]):
        x=ST+.079 if i%2==0 else RIGHT-2.654
        y=-1.931 if i%2==0 else -.994
        p.slab('mulberry',x,y,RIGHT+.636,.407,h-.401,h-.119)
        p.slab('rush',x,y,RIGHT+.644,y+.211,h-.217,h+1.216)
        p.slab('lab_pink',x-.022,y-.051,RIGHT+.69,y+.245,h+1.173,h+1.297)
        for u in (x,RIGHT+.477):
            p.slab('raspberry',u,y,u+.205,.407,h-.261,h+1.182)
        if i<4:
            p.slab('raspberry',RIGHT+.304,-.281,RIGHT+.671,.27,h-.113,FLOORS[i+2]-1.951)
            p.slab('raspberry',RIGHT-1.422,-.28,RIGHT+.671,.263,FLOORS[i+2]-2.194,FLOORS[i+2]-1.864)
            p.slab('raspberry',RIGHT-1.763,-.28,RIGHT-1.418,.262,FLOORS[i+2]-2.209,FLOORS[i+2]-.035)
            p.rail((ST+.098,.419,h),(LEFT,.419,h),1.192,1.011,'lab_base',True)
    # First landing continues onto the cross gallery through an opening.
    p.slab('marl',LEFT-.051,4.844,EDGE,5.151,LAND-.046,MID+.024)
    p.slab('step',ST-.052,4.724,LEFT-.113,HALL+.351,LAND-.311,LAND)
    p.slab('ivory',ST-.204,4.825,ST+.055,HALL+.229,LAND-.112,MID)
    p.slab('step',ST-.02,5.122,EDGE,A,.011,LAND-.26)
    p.slab('marl',ST-.02,5.122,EDGE,HALL,MID-.018,top)


def gallery(p):
    p.slab('terrazzo',ST,-3.079,END,A+.163,-.133,FLOORS[0])
    a=HALL
    b=a+4.151
    p.slab('step',ST-.041,a,W+.193,b,LAND-.264,LAND)
    p.slab('lab_ash',ST,a,W,b,MID-.323,MID+.089)
    for y in (a,b):
        x=LEFT-.119 if y==a else ST
        p.slab('marl',x,y-.142,W-.351,y+.123,LAND-.081,LAND+.701)
        p.slab('lab_lip',x,y-.112,W-.351,y+.138,MID-.779,MID-.232)
        if y==a:x=EDGE+.164
        glazed(p,(x,y),(W-.42,y),LAND+.574,MID-.741,2.47,PALE,'anodized',cross=0)
        for j in range(11):
            u=END+6.431*j
            p.box('lab_lip',u,y,(LAND+MID)/2,.372,.481,MID-LAND)
            p.box('light',u,y+(.264 if y==a else -.285),MID-.794,.113,.085,.662)
    p.slab('rosebrick',ST,a,ST+.151,b,LAND,MID)
    p.slab('lab_lip',LEFT-.218,4.917,LEFT+.014,a,LAND,LAND+1.103)
    glazed(p,(LEFT-.132,5.098),(LEFT-.132,a),LAND+1.027,MID-.043,1.718,PALE,'steel')
    for i,(z,t) in enumerate(LEVELS[1:],1):
        for y in (.42,A-.319):
            glazed(p,(EDGE+.022,y),(END,y),z,t,1.36,PALE,'steel')
            direction=-1 if y<A/2 else 1
            p.slab('lab_base',EDGE,y,END-.572,y+direction*1.311,z-.233,z+.087)
            p.slab('lab_pink',EDGE+.067,y+direction*1.31,END-.597,
                   y+direction*1.498,z-.09,z+1.944)
            for j in range(7):
                u=EDGE+.226+j*.941
                p.box('rush',u,y+direction*1.508,z+.961,.084,.051,2.012)
            p.slab('lab_base',EDGE,y,END-.089,y+.233,t-.811,t)
    for i,x in enumerate((EDGE,END)):
        p.slab('lab_base',x-.082,-.012,x+.186,A,0.,LAND-.164)
        for j in range(6):
            y=1.662+4.647*j
            p.box('terrazzo',x+(-.241 if i else .246),y,2.284,.172,.326,4.467)
            p.box('light',x+(-.329 if i else .341),y,2.582,.044,.161,2.451)
    p.slab('lab_base',EDGE,0.,END,A,LAND-.283,LAND)
    for j in range(6):
        p.box('light',(EDGE+END)/2,1.592+4.638*j,LAND-.315,3.214,.146,.062)
    p.slab('inside',LEFT+.155,5.323,EDGE-.015,a-.25,LAND-.151,MID-.819)
    p.slab('inside',ST+.132,b+.04,END-.178,A-.687,LAND,E-.394)
    p.slab('inside',ST+.131,5.131,END-.178,A-.674,MID,E-.416)


def side(s):
    p=part(s,'research_4_walk','青石底廊与临草坪花格')
    x=W+1.531
    u=W+7.321
    y=START
    v=FINISH
    cover(s,p,W,y,u,v)
    cover(s,p,u-.071,40.119,137.161,45.841)
    p.slab('walk',W-.126,y-5.443,u+.047,v+7.331,-.19,.049)
    p.slab('lab_ash',x,y,u,v,LAND-.392,LAND-.074)
    p.slab('step',x,y,u,v,LAND-.099,LAND)
    p.slab('marl',W-.12,y,x+.213,AR,LAND-.291,LAND)
    p.slab('walk',W-.182,HALL+.112,x+.21,HALL+4.104,LAND-.054,LAND+.006)
    p.slab('lab_lip',W-.142,B,x+.142,v,LAND-.213,LAND)
    p.slab('lab_ash',u-.46,40.263,137.059,45.842,MID-.753,MID-.352)
    p.slab('lab_lip',x,y,u,v,MID-.846,MID-.312)
    p.slab('slate',x+.132,y+.124,u-.176,v-.124,MID-.323,MID-.261)
    for c in (x+.07,u-.165):
        p.wall('parchment',(c,y),(c,v),MID-.932,MID+.351,.306)
        if c>u-.417:
            p.wall('lab_ash',(c,y),(c,v),LAND-.456,LAND+1.056,.354)
        else:
            p.rail((c,AR-.093,LAND),(c,B+.083,LAND),1.157,1.849,'steel',True)
        for j in range(11):
            r=y+.461+(v-y-.89)*j/10
            p.box('marl',c,r,MID/2-.286,.484,.591,MID-.238)
            p.box('lab_lip',c+.263,r,MID/2-.233,.093,.61,MID-.354)
            p.box('slate',c,r,.288,.53,.656,.598)
            if c<u-.42:continue
            p.box('light',X,r,LAND-.475,2.359,.122,.088)
            p.box('light',X,r,MID-.913,1.814,.173,.102)
            p.box('lab_band',X,r,MID-.918,6.981,.403,.287)
    for y0,y1 in ((y,AR),(B,v)):
        for j in range(7):
            r=y0+(y1-y0)*(j+.5)/7
            p.box('lab_lip',x-1.021,r,MID-.277,2.104,.393,.616)
    for r in (y,v):
        p.rail((W-.021,r,LAND),(u,r,LAND),1.125,1.844,'anodized',True)
        p.slab('parchment',W,r-.373,u,r+.048,LAND-.374,LAND+.537)
    # Staggered openings on a diagonal screen, kept away from the walking line.
    for j in range(58):
        r=y+(v-y)*j/58
        for i in range(4):
            z=LAND+.677+i*.885
            p.beam('lab_lip',(u+.041,r,z),(u+.041,r+.689,z+.878),.135)
            p.beam('lab_lip',(u+.041,r+.689,z+.878),(u+.041,r+1.377,z),.135)
            if (j*7+i)%5 in (0,1):
                p.box('lab_ash',u+.013,r+.684,z+.388,.142,.327,.431,0.)
    for j in (0,1):
        r=40.416+j*5.315
        p.box('lab_lip',130.24,r,MID-.475,13.613,.27,.96)
        for c in (129.08,136.698):
            p.box('marl',c,r,MID/2-.253,.553,.519,MID-.339)
    p.slab('walk',u-.031,40.076,147.5,46.371,-.138,.041)


def build(s):
    p=part(s,'research_4_lobby','绛色折返与门厅')
    stairs(p)
    gallery(p)
    cover(s,p,ST-.25,-4.389,END+.35,A)
    side(s)
