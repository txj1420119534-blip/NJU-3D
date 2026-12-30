"""Puyuan court. Geometry estimated from two campus maps and gallery motifs.

Three low roofs are inferred between A, B and C. Keep these separate from
the surveyed towers and retain a through-route along v=439.4.
"""
from math import pi,cos,sin
from random import Random
from geometry import SCALE,rect,ring
from facade import hip,glazed
from plants import bulb,spray
from borders import curve

ROW=439.4


def sheet(s,key,x0,v0,x1,v1):
    s.meta.setdefault('pu_annex',{})[key]=[(x0,v0),(x1,v0),(x1,v1),(x0,v1)]


def gate(s,park):
    p=s.site('05_housing','pu_lodge','朴园 | 双侧门房与木格廊',487.27,ROW,tags=(26,))
    hip(p,-2.08,0.,12.67,26.59,4.51,2.01,1.35)
    p.slab('walk',-14.42,-13.89,11.39,13.89,-.173,.016)
    p.slab('grey_tile',-14.22,-3.41,11.31,3.41,-.036,.046)
    s.avoid(p,rect(-1.,.0,27.44,29.54))
    for sign in (-1,1):
        y=sign*8.02
        p.box('shell',-1.81,y,1.937,11.93,8.86,3.937)
        p.box('oak',-1.74,y,3.902,12.34,9.32,.411)
        for side in (-1,1):
            x=-1.81+side*6.01
            glazed(p,(x,y-2.76),(x,y+2.76),.72,3.276,1.131,'jade','steel')
            for j in range(5):
                p.box('teak',x+.184*side,y-2.81+1.36*j,2.043,.379,.097,2.727)
        p.box('clay',-2.14,y-sign*4.47,2.021,10.98,.204,3.987)
        p.box('ink',-1.25,y-sign*4.65,1.554,4.67,.101,3.026)
        for i in range(7):
            p.box('oak',-3.71+i*.812,y-sign*4.79,1.556,.122,.079,3.204)
        for i in range(8):
            y0=sign*(1.819+i*.214)
            p.box('steel',-7.54,y0,1.379,.154,.051,2.71)
        p.box('charcoal',-7.54,sign*2.542,2.74,.181,1.83,.179)
        ancillary=(-1.81,sign*8.02,11.93,8.86)
        x,y,w,d=ancillary
        sheet(s,'pu_lodge_'+('s' if sign<0 else 'n'),487.27+(x-w/2)/SCALE,
              ROW-(y+d/2)/SCALE,487.27+(x+w/2)/SCALE,ROW-(y-d/2)/SCALE)
    # Ceiling boards do not span the full thickness of the pitched roof.
    for sign in (-1,1):
        p.box('oak',-8.174,sign*8.02,.421,.126,8.24,.487)
        p.box('teak',-8.19,sign*8.02,3.339,.212,8.84,.284)
        for j in range(24):
            if 8<=j<15:continue
            p.box('cedar',-8.33,sign*(4.21+j*.328),2.006,.133,.117,2.849)
    for i in range(21):
        p.box('cedar',-9.41+i*.741,0,3.924,.348,6.934,.381)
    for side in (-1,1):
        p.box('opal',-1.95,side*2.391,3.814,12.77,.241,.219)
    hip(p,6.96,0.,7.79,11.17,3.776,1.469,.734,detail=False)
    for y in (-4.71,-3.,3.,4.71):
        p.box('ivory',10.41,y,1.831,.372,.369,3.684)
    park.local(p,'human',-1.39,1.961,.064,pi*.937,conf=7)
    for i in range(5):park.local(p,'bike',6.98+i*.824,-7.46,.034,1.644)


def wing(s,park,key,name,U,V,A,B,ret,south=False):
    u=(U+A)/2;v=(V+B)/2
    w=(A-U)*SCALE;d=(B-V)*SCALE
    p=s.site('05_housing',key,name,u,v,tags=(26,))
    sheet(s,key,U,V,A,B)
    s.avoid(p,rect(0,0,w+1.39,d+.94))
    h=7.87
    hip(p,0.,0.,w,d,h,2.98,.817)
    p.box('inside',0,0,h/2-.06,w-1.46,d-1.31,h-.21)
    p.box('slate',0.,0.,.043,w+.31,d+.31,.213)
    p.box('shell',0.,0.,3.934,w+.32,d+.31,.534)
    p.box('teak',0.,0.,7.27,w+.334,d+.334,.401)
    poly=rect(0,0,w,d)
    for i,(e,f) in enumerate(zip(poly,poly[1:]+poly[:1])):
        for lo,hi in ((.264,3.752),(4.169,7.103)):
            glazed(p,e,f,lo,hi,1.518,('ink','vision','sky','vision'),'iron',mull=.086)
        n=round((w if i%2==0 else d)/1.56)
        for j in range(n+1):
            t=j/n
            x=e[0]+t*(f[0]-e[0]);y=e[1]+t*(f[1]-e[1])
            p.box('ivory' if j%4==0 else 'teak',x,y,3.817,
                  .45 if j%4==0 else .213,.45 if j%4==0 else .211,7.516)
    X,Y,Z,T=ret
    sheet(s,key+'_return',X,Y,Z,T)
    x=((X+Z)/2-u)*SCALE;y=(v-(Y+T)/2)*SCALE
    W=(Z-X)*SCALE;D=(T-Y)*SCALE
    s.avoid(p,rect(x,y,W+.608,D+.319))
    p.box('cloud',x,y,3.86,W,D,7.76)
    hip(p,x,y,W,D,h-1.038,1.75,.923,detail=False)
    for sign in (-1,1):
        X1=x+sign*(W*.5+.037)
        glazed(p,(X1,y-D*.46),(X1,y+D*.46),.199,6.802,1.86,'jade','iron',cross=3)
    a=y+(1 if south else -1)*.502*D
    glazed(p,(x-W*.45,a),(x+W*.45,a),.047,6.82,1.741,'bronze','charcoal',cross=3)
    p.box('brass',x,a,3.29,W+.17,.228,.165)
    p.box('oak',x,a,3.544,5.93,.96,.233)
    p.box('ink',x,a+(.092 if south else -.092),1.623,4.119,.154,3.251)
    park.local(p,'human',x+2.213,a+(1.25 if south else -1.25),.017,1.61,conf=3 if south else 6)


def gallery(s,park):
    wing(s,park,'pu_house_n','朴园 | 北侧院屋',503.82,420.11,531.21,432.83,
         (521.55,433.41,531.18,436.44))
    wing(s,park,'pu_house_s','朴园 | 南侧院屋',506.21,445.02,531.44,457.67,
         (506.48,442.31,515.44,444.49),True)
    p=s.site('05_housing','pu_lane','朴园 | 侧廊与沿院通道',515.,ROW,tags=(26,))
    p.slab('walk',-21.31,-3.229,25.41,3.229,-.146,.032)
    p.slab('step',-19.41,-11.,21.77,11.,-.176,.021)
    s.avoid(p,rect(0.,0.,45.017,22.36))
    for sign in (-1,1):
        for j in range(8):
            x=-18.74+j*5.63
            p.box('stone',x,2.89*sign,1.846,.281,.264,3.684)
            p.box('teak',x,2.89*sign,3.579,.432,.459,.232)
        p.box('cedar',.98,sign*2.912,3.696,40.07,.371,.294)
        p.box('steel',.98,sign*3.066,3.873,40.86,.239,.147)
        for j in range(7):
            p.box('light',-16.04+5.63*j,sign*2.43,3.731,3.19,.089,.09)
        for j in range(3):
            x=sign*(7.33+4.496*j)
            y=-sign*4.33
            park.local(p,'tree',x,y,.039,.784*j,k=.839,conf=j%3,mode='sapling')
    for i in range(37):
        x=-19.03+1.118*i
        p.box('teak',x,0,3.823,.129,6.086,.263)
        if i<36:p.box('clear',x+.556,0,3.962,1.092,5.988,.06)
    for i in range(13):
        x=-18.6+i*3.173
        p.box('stone',x,0,.033,.046,6.307,.01)


def garden(s,park):
    p=s.site('05_housing','pu_stones','朴园 | 石景与环庭步道',467.96,ROW,tags=(26,))
    p.slab('walk',-25.74,-2.43,13.921,2.43,-.215,.027)
    p.slab('step',8.67,-21.64,12.42,21.64,-.217,.033)
    p.circlewall('step',-.97,.35,13.4,13.61,2.78,-.19,.041,n=52)
    s.avoid(p,rect(-1.,0.,29.88,30.47))
    p.slab('moss',-12.19,-11.92,8.416,11.72,-.137,-.033)
    rng=Random(96116)
    for side in (-1,1):
        y=side*6.111
        p.prism('stone',ring(-1.671,y,7.21,3.457,34),-.098,.084)
        p.prism('pond',ring(-1.671,y,7.014,3.308,34),.072,.103)
        for i in range(28):
            t=i*pi/14
            x=-1.671+7.083*cos(t)
            Y=y+side*3.339*sin(t)
            h=rng.uniform(.229,.716)*(1+.621*cos(t*3))
            bulb(p,('stone','slate','limestone'),x,Y,.074+.151*h,
                 .796,.564,h,9,4,rng,.269)
            for j in range(5):
                A=x+rng.uniform(-.61,.61)
                B=Y+rng.uniform(-.81,.81)
                bulb(p,('limestone','base','stone'),A,B,.137,.292,.201,
                     rng.uniform(.079,.271),6,3,rng,.242)
                if j%2==1:spray(p,(A,B,.214),t+j,('linden','grass_dark','reed'),rng,12,.341)
            if i%3==0:park.local(p,'reed',x,Y,.074,t,k=.511+.44*rng.random())
        curve(p,-1.11,y*.143,10.47,10.51,.139*side,3.01*side,1.25,.562,
              733+side,0 if side>0 else 3,.044,n=31)
        for j,(x,offset) in enumerate(((-8.844,7.091),(-1.841,10.122),(5.676,7.931))):
            park.local(p,'tree',x,offset*side,.017,.94*j,
                       k=.921+.083*j,conf=j,mode='sapling')
        park.local(p,'bench',9.41,6.16*side,.043,-pi*.5)
        park.local(p,'light',10.31,8.73*side,.022,.27,k=.813)
    park.local(p,'human',3.14,1.02,.031,-1.14,conf=5)


def build(s,park):
    gate(s,park)
    gallery(s,park)
    garden(s,park)
    corner=s.site('05_housing','pu_bend','朴园 | 丙栋转角花池',547.63,457.61,tags=(26,))
    corner.prism('stone',ring(0.,0.,8.87,2.33,38),-.18,.133)
    corner.prism('earth',ring(0.,0.,8.66,2.13,38),.12,.169)
    curve(corner,.0,.0,8.42,2.051,.0,pi*2,1.16,.546,42,3,.167,False,51)
    for j in range(3):
        park.local(corner,'tree',-5.47+5.48*j,.031,.144,1.69*j,
                   k=.913+j*.109,conf=2+j,mode='sapling')
    s.avoid(corner,rect(0.,0.,17.84,4.83))
