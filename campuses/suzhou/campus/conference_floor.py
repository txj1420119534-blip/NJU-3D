"""Interpreted ground-floor circulation at #35, separate from the roof.

The entrance and volume relationships follow F2/10/12 and the campus maps.
Lobby dressing and the movable divisions in the meeting room follow F13–25.
The edits between these flights prevent using them as a survey traverse.
"""
from math import sin,cos,pi
from geometry import rect
from facade import glazed
from conference import piece,X0,X1,Y0,Y1,WELL0,WELL1,BASE,FLOOR
from conference_roof import (LEFT,FRONT,BACK,BAY,RIGHT,NORTH,INNER,END,TAIL,
                             SOFFIT,CAP,LOBBY)
AX=85.918
DOOR=-190.641
HALL=-154.419
UP=5.774
LOWER=FLOOR-.01
LATERAL=[.5*(a+b) for a,b in ((Y0+2.313,WELL0),(WELL1,Y1-2.313))]
SOUTH=HALL-12.96
MID=HALL+12.96
EXITS=((-1,HALL-15.619,174.835,-.331),(1,HALL+18.121,163.661,-.331))
STRIPS=[LEFT+j*BAY for j in range(2,13)]
EAST_PATH=[(148.012,-200.521),(164.119,-200.521),(173.93,-197.751),
           (179.961,-192.363),(180.412,-187.258),
           (EXITS[0][2],EXITS[0][1]),(EXITS[1][2],EXITS[1][1]),
           (158.822,-121.552),(155.373,-112.722)]


def lintel(m,x,y,w,d,top=SOFFIT,z=3.86):
    m.box('graphite',x,y,(top+z)*.5,w,d,top-z)
    m.box('alum',x,y,z,w+.123,d+.113,.211)


def sidewall(m,x,a,b,openings,mat,top=SOFFIT):
    y=a
    for center,width in [*sorted(openings),(b,0.)]:
        if center-width>y+.05:
            glazed(m,(x,y),(x,center-width),FLOOR,top,1.647,mat,'steel',cross=2)
        if width:
            lintel(m,x,center,.126,width*2,top)
            for sign in (-1,1):
                m.box('iron',x,center+width*sign,1.987,.234,.081,3.932)
                m.box('alum',x,center+(width+.478)*sign,.984,.149,.041,.788)
        y=center+width


def glazed_end(m,a,b,y,x=AX,top=SOFFIT):
    for u,v in ((a,x-2.672),(x+2.672,b)):
        glazed(m,(u,y),(v,y),FLOOR,top,1.413,'clear','iron',cross=2)
    lintel(m,x,y,5.344,.173,top,3.702)
    for sign in (-1,1):
        m.box('charcoal',x+sign*2.666,y,1.908,.079,.179,3.78)
        m.box('iron',x+sign*3.399,y,1.394,.052,.25,1.84)


def bays(m):
    # Plinth and exposed reveals of the large hall.
    m.slab('terrazzo',LEFT-.249,BACK-.116,RIGHT+.251,NORTH+.324,-.151,FLOOR)
    m.slab('inside',LEFT+.433,BACK+.112,RIGHT-.303,SOUTH,SOFFIT-.176,SOFFIT)
    m.slab('inside',LEFT+.433,MID,RIGHT-.303,NORTH-.287,SOFFIT-.176,SOFFIT)
    u=LEFT+.433
    for x in STRIPS:
        m.slab('inside',u,SOUTH,x-.676,MID,SOFFIT-.176,SOFFIT)
        u=x+.634
    m.slab('inside',u,SOUTH,RIGHT-.303,MID,SOFFIT-.176,SOFFIT)
    for a,b in ((LEFT,LEFT+2.414),(RIGHT-2.209,RIGHT)):
        for y in (NORTH,BACK):
            m.slab('titanium',a,y-.137,b,y+.159,FLOOR,SOFFIT)
    sidewall(m,LEFT,BACK,NORTH,[(HALL,2.806)],'clear')
    sidewall(m,RIGHT,BACK,NORTH,[(y,2.428) for sign,y,x,k in EXITS],'jade')
    for j in range(14):
        x=LEFT+j*BAY
        for y in (BACK,NORTH-1.887):
            a,b=(x+.269,y),(x+BAY,y)
            glazed(m,a,b,FLOOR,SOFFIT,1.304,'clear' if y==BACK else 'vision','steel',cross=2)
            m.slab('iron',x,y-.313,x+.274,y+.528,FLOOR,SOFFIT+.229)
            m.slab('titanium',x,y-.423,x+.326,y+.071,6.177,SOFFIT+.164)
    for i in range(7):
        y=BACK+2.137+i*7.377
        if i==5:y=HALL+20.893
        m.box('alum',RIGHT+.071,y,5.54,.614,.471,11.133)
        m.box('steel',RIGHT+.164,y,.377,.572,.819,.659)
        m.box('lilac',RIGHT+.372,y,8.457,.114,.616,4.736)
    m.slab('pearl',RIGHT-1.17,BACK-.219,RIGHT+1.643,NORTH-.583,5.491,5.732)
    approaches(m)


def approaches(m):
    # The outer strip follows the oblique centre line of forum_e.
    x,y=EAST_PATH[-1]
    m.slab('walk',x-2.712,y-2.017,x+2.382,y+2.134,-.123,.054)
    for sign,y,x,k in EXITS:
        u,v=y-1.941,y+1.941
        def ramp(x0,x1,z,Z,t0=0.,t1=0.):
            corners=[(x0+t0*(u-y),u),(x1+t1*(u-y),u),
                     (x1+t1*(v-y),v),(x0+t0*(v-y),v)]
            m.inclined('step',corners,[z,Z,Z,z],.176)
        ramp(RIGHT+.166,RIGHT+3.174,.056,.056)
        ramp(RIGHT+3.174,x-1.486,.056,.057,t1=k)
        ramp(x-1.486,x-.054,.057,.047,k,k)
        for side in (-1,1):
            w=y+side*1.953
            a=(RIGHT+3.213,w,.049)
            b=(x-2.561+k*(w-y),w,.054)
            m.beam('stone',a,b,.139,.128)
            for j in range(4):
                t=(j+.5)/4
                X=a[0]+(b[0]-a[0])*t
                m.box('iron',X,w+side*.268,.179,.135,.131,.763)
                m.box('opal',X,w+side*.268,.516,.153,.153,.086)


def south_wing(m):
    m.slab('terrazzo',LEFT-.061,FRONT-.137,RIGHT+.213,INNER+.831,-.163,FLOOR)
    m.slab('paper',LEFT,FRONT+.151,RIGHT,INNER+.33,SOFFIT-.319,SOFFIT)
    # The repeated vertical returns read as red fins from the green.
    for i in range(14):
        x=LEFT+i*BAY
        y=FRONT+.36
        face='cherry' if i<2 else 'vermilion' if i%5!=4 else 'steel'
        m.slab(face,x,y,x+.235,y+2.238,FLOOR,SOFFIT)
        m.slab('iron',x,y-.057,x+.245,y+.09,FLOOR,SOFFIT)
        m.slab('steel',x+.163,y+1.812,x+BAY,y+2.136,5.479,5.812)
        glazed(m,(x+.213,y+2.019),(x+BAY,y+2.019),FLOOR,SOFFIT,1.354,
               'clear','iron',cross=2)
        for j in range(6):
            u=x+BAY*j/6
            m.box('alum',u,FRONT-.674,5.699,.054,5.936,.142)
        m.slab('veilglass',x,FRONT-3.619,x+BAY,FRONT+2.343,5.693,5.744)
        m.box('steel',x+BAY*.5,FRONT-3.635,5.624,BAY,.147,.216)
        glazed(m,(x,INNER),(x+BAY,INNER),FLOOR,SOFFIT,1.291,'clear','steel',cross=2)
        if i%2==0:
            m.box('iron',x+.423,INNER-.194,5.543,.393,.614,11.013)
            m.box('opal',x+2.981,INNER-4.217,SOFFIT-.377,4.794,.156,.121)
    y=(INNER+FRONT)*.5+.471
    for x in (LEFT,RIGHT):
        sidewall(m,x,FRONT+2.117,INNER,[(y,1.974)],'vision')
    # Elevated slot and three separation strips between meeting rooms and hall.
    m.slab('step',LEFT-.21,INNER+.448,RIGHT+.16,BACK+.044,-.178,.035)
    for j in range(7):
        x=LEFT+(j+.5)*BAY*2
        if j not in (1,3,6):
            m.slab('stone',x-2.561,INNER+1.62,x+2.583,BACK-2.286,.028,.379)
            m.slab('fern',x-2.484,INNER+1.717,x+2.413,BACK-2.347,.35,.428)


def lobby_walls(m):
    # Glazed exterior and an entrance recessed behind the three folds.
    m.slab('terrazzo',LOBBY-.081,DOOR-.068,CAP+.115,TAIL+.087,-.139,FLOOR)
    m.slab('terrazzo',CAP+.037,FRONT+.286,LEFT-.025,NORTH-.21,-.149,LOWER)
    m.slab('alloy',CAP-.082,FRONT+.316,LEFT+.035,NORTH-.206,SOFFIT-.197,SOFFIT+.039)
    glazed_end(m,LOBBY,CAP,TAIL)
    right=[((INNER+FRONT)*.5+.471,1.974),(HALL,2.806),(-115.226,2.136)]
    sidewall(m,CAP,DOOR,TAIL,right,'clear')
    left=[(y,2.2) for y in LATERAL]+[(-110.671,2.131)]
    sidewall(m,LOBBY,DOOR,TAIL,left,'clear')
    for i in range(18):
        y=DOOR+1.362+5.55*i
        for x in (LOBBY+.418,CAP-.413):
            if any(abs(y-k)<d+.721 for k,d in (right if x>AX else left)):
                continue
            m.box('paper',x,y,SOFFIT*.5,.836,1.034,SOFFIT-.039)
            m.box('steel',x,y,.117,.85,1.049,.156)
            if x>AX:
                m.box('brass',x-.448,y,2.176,.166,.523,.898)
                m.box('amber',x-.568,y,2.179,.177,.428,.594)
    for y in LATERAL:
        m.slab('terrazzo',X1+.259,y-2.676,LOBBY,y+2.676,-.118,LOWER)
        m.slab('titanium',X1-.752,y-2.512,LOBBY+.217,y+2.512,5.316,5.821)
        for i in (-1,1):
            k=y+2.491*i
            glazed(m,(X1-.911,k),(LOBBY,k),FLOOR,5.341,1.419,'clear','steel')
    # Wood wall above the door to the meeting hall.
    for y,d in right:
        m.box('oak',CAP-.182,y,6.783,.274,d*2+1.42,4.389)
        for i in range(23):
            m.box('teak',CAP-.407,y+(i-11)*(2*d+.971)/22,6.764,.317,.129,4.204)
        for sign in (-1,1):
            m.box('oak',CAP-.211,y+sign*(d+.222),2.607,.43,.43,5.141)
        m.box('opal',CAP-.392,y,4.576,.083,d*2+.513,.071)
    m.slab('paper',LOBBY,END,CAP,TAIL,SOFFIT-.179,SOFFIT)
    for j in range(8):
        y=END+4.174*j
        for x in (LOBBY+4.373,CAP-4.317):
            m.box('opal',x,y,SOFFIT-.221,5.271,.119,.088)


def shell(s):
    m=piece(s,'link','通高大厅、两处过厅和北通道')
    lobby_walls(m)
    q=piece(s,'podium','南会议翼、北厅围护与采光缝')
    bays(q)
    for _,y,x,k in EXITS:
        s.avoid(q,rect((RIGHT+x)*.5,y,x-RIGHT,5.151))
    south_wing(q)
