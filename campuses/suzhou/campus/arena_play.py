"""Replaceable court layout at #30. East-west spans and lobby heights
depend on the envelope. Indoor sports and seating are spatial hypotheses.
"""
from math import pi,sin,cos,acos
from geometry import GRID,arc
from gym_frame import point
from gym_shell import W,E,part

C=(W+E)*.5
Y=30.5
FLOOR=.038
DECK=3.791
BASE=.021
DEPTH=9.1
EDGE=11.42
AISLES=(25.375,35.625)
SHUTTLE=[(C+(i-1.5)*9.236,-Y+j*9.596) for j in (-1,1) for i in range(4)]


def proto(s,key,label):
    return s.part('06_sport','gym_'+key,'体育馆 | '+label,tags=(30,),proto=True)


def band(m,tone,x,y,r,w,z,lo=0.,hi=2*pi,n=80):
    a=arc(x,y,r+w/2,r+w/2,lo,hi,n)
    b=arc(x,y,r-w/2,r-w/2,lo,hi,n)
    for i in range(n):
        m.poly(tone,[(*v,z) for v in (a[i],a[i+1],b[i+1],b[i])])


def court(s):
    """A 28 × 15 m line layout on staggered boards, plus both run-offs."""
    p=part(s,'gym_parquet','主场 | 拼板与边区')
    p.slab('court_maroon',C-EDGE,10.12,C+EDGE,50.88,BASE,FLOOR-.002)
    # The grain, colour groups and joints are deliberately subtle.
    for i in range(120):
        x=C-9.9+i*.165
        y=Y-16.58
        j=0
        while y<Y+16.579:
            v=min(y+(1.716 if j else .381+.206*(i*37%7)),Y+16.58)
            if Y+16.58-v<.17:v=Y+16.58
            tone=('court_maple','court_honey','court_maple','court_light',
                  'court_maple','court_maple','court_light')[(i*11+j*13+i*j*3+i*i)%7]
            p.poly(tone,[(u,t,FLOOR)for u,t in ((x,y),(x+.163,y),(x+.163,v-.002),(x,v-.002))])
            j+=1
            y=v
    p=part(s,'gym_arena','主场 | 端线、罚球区与三分弧')
    def line(x,y,w,d,tone='white'):
        p.box(tone,x,y,FLOOR+.0048,w,d,.0036)
    p.cylinder('court_maroon',C,Y,FLOOR-.002,FLOOR+.002,1.814,64)
    for r,w,c in [(1.8,.05,'line'),(1.629,.051,'court_wine'),(.849,.059,'line')]:
        band(p,c,C,Y,r,w,FLOOR+.004)
    for sign in (-1,1):
        line(C+sign*7.525,Y,.05,28.10)
        line(C,Y+sign*14.025,15.05,.05)
        yf=Y+sign*8.225
        ye=Y+sign*12.425
        line(C,yf,4.9,.05)
        p.box('court_wine',C,Y+sign*11.101,FLOOR,4.9,5.798,.004)
        band(p,'white',C,yf,1.775,.05,FLOOR+.007)
        a=acos(6.575/6.725)
        b=0. if sign<0 else pi
        band(p,'white',C,ye,6.725,.05,FLOOR+.007,b+a,b+pi-a)
        band(p,'line',C,ye,1.275,.05,FLOOR+.007,b,b+pi,n=32)
        for side in (-1,1):
            line(C+side*6.575,Y+sign*12.506,.05,3.014)
            line(C+side*2.425,Y+sign*11.111,.05,5.78)
            line(C+side*1.275,ye+sign*.195,.05,.39)
            for k in (8.89,9.76,10.21,11.13,12.04):
                line(C+side*2.511,Y+sign*k,.16,.045)
            line(C+side*8.48,Y+sign*6.19,.128,14.3,'court_wine')
            line(C+side*9.6,Y+sign*8.05,.119,16.02,'court_maroon')
    line(C,Y,15.301,.05)


def basket(s):
    """Portable base, paired struts, clear shield, open rim and woven net."""
    p=proto(s,'baskets','主场 | 移动篮架、篮板和网绳')
    for sign in (-1,1):
        p.add(*point(C,Y+sign*12.425,FLOOR),GRID+(0 if sign>0 else pi))
    p.box('court_maroon',0.,4.748,.317,1.375,2.101,.622)
    p.box('court_wine',0.,3.785,1.099,1.244,.436,2.102)
    p.box('white',0.,3.557,1.076,.112,.03,1.814)
    p.box('court_maroon',0.,2.071,2.818,.437,3.251,.213)
    for k in (-1,1):
        p.beam('pearl',(.372*k,5.31,.463),(.183*k,3.45,3.135),.157,.191)
        p.beam('pearl',(.411*k,4.118,.415),(.182*k,2.287,3.138),.17,.172)
        p.beam('alum',(.292*k,3.431,3.14),(.766*k,.47,3.878),.111,.082)
        p.beam('pearl',(.183*k,3.55,3.08),(.147*k,.474,3.08),.134,.24)
        for v in (4.13,5.47):
            p.tube('shadow',(.601*k,v,.123),(.719*k,v,.123),.119,n=16)
    p.box('veilglass',0.,.391,3.425,1.8,.024,1.05)
    for w,z,h,d in ((1.8,3.425,1.05,.421),(.59,3.25,.45,.358)):
        for k in (-1,1):
            p.box('white',k*(w-.05)/2,d,z,.05,.039,h)
            p.box('white',0.,d,z+k*(h-.05)/2,w,.039,.05)
    p.box('court_wine',0.,.378,2.889,1.822,.145,.098)
    p.box('amber',0.,.317,3.022,.165,.221,.065)
    p.circlewall('amber',0.,0.,.244,.244,.019,3.031,3.05,n=36)
    def v(i,j):
        a=(i+(j%2)*.5)*pi/6
        r=(.229,.198,.17,.148,.14,.135)[j]
        return r*cos(a),r*sin(a),3.034-j*.083
    for j in range(5):
        for i in range(12):
            for h in (0,1 if j%2 else -1):
                p.tube('white',v(i,j),v(i+h,j+1),.00325,n=4,cap=False)
    # Shot-clock housings are unpowered in this configuration.
    p.box('display',0.,.489,4.246,.642,.14,.399)
    p.box('steel',0.,.521,3.931,.104,.118,.332)
    p.box('iron',0.,.413,4.242,.557,.026,.324)


def practice(s):
    m=part(s,'gym_training','训练厅 | 地胶与周围缓冲带')
    m.slab('net_edge',C-20.618,-50.843,C+20.618,-10.321,BASE,FLOOR-.004)
    p=proto(s,'shuttle','训练厅 | 双打场地')
    n=proto(s,'netting','训练厅 | 立柱、滚轮与垂网')
    for x,y in SHUTTLE:
        for q in (p,n):q.add(*point(x,y,FLOOR),GRID)
    p.box('net_floor',0.,0.,-.004,8.424,17.21,.008)
    for sign in (-1,1):
        for x in (3.03,2.57):
            p.box('white',x*sign,0.,.002,.04,13.4,.004)
        for y in (6.68,5.92,1.96):
            p.box('white',0.,y*sign,.002,6.1,.04,.004)
        p.box('white',0.,4.33*sign,.002,.04,4.725,.004)
        # Pair of weighted bases just outside the double sidelines.
        n.box('lane_blue',sign*3.335,0.,.121,.617,.307,.193)
        n.box('alum',sign*3.551,0.,.23,.095,.292,.071)
        n.cylinder('ochre',sign*3.05,0.,.031,1.55,.033,10)
        n.cylinder('white',sign*3.05,0.,1.427,1.55,.037,10)
        n.beam('ochre',(sign*3.05,0.,.696),(sign*3.467,0.,.159),.043)
        for k in (-1,1):
            n.tube('shadow',(sign*3.546,k*.126,.051),(sign*3.546,k*.181,.051),.051,n=9)
        p.box('net_edge',0.,sign*7.874,.002,7.966,.072,.004)
    def line(x,d):
        return x,0.,1.524+.026*(x/3.05)**2-d
    # Net drop 760 mm. Coarser visual mesh spacing for the walk model.
    for j in range(76):
        x=6.1*(j/76-.5)
        u=x+6.1/76
        for k in range(10):
            a,b=(0.,.042) if k==0 else (.084*k-.003,.084*k+.002)
            n.poly('white' if k==0 else 'net_strand',
                   [line(x,b),line(u,b),line(u,a),line(x,a)])
        n.poly('net_strand',[line(x,.756),line(x+.005,.756),line(x+.005,.041),line(x,.041)])
    n.beam('net_strand',line(-3.05,.762),line(3.05,.762),.01)
    for sign in (-1,1):
        for j in range(2):
            for y in (-20.906,-40.094):
                x=C+sign*(19.71+j*.123)
                m.box('oak',x,y,.451,.103,3.689,.078)
                for k in (-1.,1.):m.box('iron',x,y+k*1.225,.237,.072,.085,.43)


def seating(s):
    """Two banks. Ten terraces and three units of sixteen per row."""
    p=part(s,'gym_tiers','主场 | 阶梯看台及通道')
    shells={}
    for tone in ('upholstery','wine_seam','cloud','cherry'):
        m=proto(s,'seats_'+tone,'主场 | 联排翻椅')
        shells[tone]=m
        m.box('iron',.077,0.,.263,.112,2.107,.113)
        for k in (-1,1):
            m.box('iron',.06,k*.62,.162,.104,.092,.292)
        for k in range(4):
            y=(k-1.5)*.54
            m.box('shadow',-.02,y,.342,.313,.393,.096)
            m.box(tone,-.028,y,.417,.403,.438,.093)
            m.beam(tone,(.14,y,.393),(.215,y,.783),.459,.059)
            m.beam(tone,(.215,y,.765),(.21,y,.852),.424,.069)
            m.box('alum',.186,y,.748,.039,.099,.04)
    dz=(DECK-FLOOR)/10
    dw=DEPTH/10
    for sign in (-1,1):
        def u(r):
            return C+sign*(EDGE+dw*r)
        a=pi if sign<0 else 0.
        for j in (-1,0,1):
            y=Y+10.25*j
            p.stair('base',u(0),y,FLOOR-.001,DEPTH,8.66,DECK-FLOOR+.001,10,a)
            for r in range(10):
                z=FLOOR+(r+1)*dz
                p.box('slate',u(r+.5),y,z-.037,dw,8.663,.078)
                for k in range(4):
                    i=4*j+k
                    tone='upholstery' if r<7 else 'wine_seam'
                    if r in (1,8) or ((r-i+1)%11 in (1,2) and 3<=r<=6):tone='cloud'
                    elif (r+i)%4==0:tone='cherry'
                    shells[tone].add(*point(u(r+.55),y+.54*4*(k-1.5),z),GRID+a)
        for y in AISLES:
            p.stair('step',u(0),y,FLOOR,DEPTH,1.59,DECK-FLOOR,20,a,'ochre')
            for k in (-1,1):
                d=y+.784*k
                p.rail((u(.12),d,FLOOR+dz*.5),(u(9.93),d,DECK),.81,1.57,'steel')
        for end in (-1,1):
            y=Y+14.622*end
            p.rail((u(.13),y,FLOOR+dz),(u(9.82),y,DECK),1.18,1.48,'steel',True)
            p.rail((u(9.98),y,DECK),(u(9.98),Y+20.4*end,DECK),1.17,1.42,'steel',True)
            p.beam('court_maroon',(u(0),y,FLOOR+.248),(u(10),y,DECK+.071),.175,.154)
        # Shared upper aisles, west bank leads to the balcony.
        p.slab('terrazzo',u(10),10.026,C+sign*24.02,50.957,DECK-.291,DECK)
        # Bear just inside the underside of the slab. Taking the posts
        # through to its upper surface produces black squares in Cycles.
        cap=DECK-.277
        for y in (12.1,21.3,30.5,39.7,48.9):
            p.box('alabaster',u(11.25),y,(cap+BASE)/2,.415,.415,cap-BASE)


def build(s):
    court(s)
    basket(s)
    seating(s)
    practice(s)
    s.meta['gym_arena']=dict(fit='inferred',basketball=[C,Y,15.,28.],
        shuttle=SHUTTLE,chair_units=240,chairs_per_unit=4,upper=DECK)
