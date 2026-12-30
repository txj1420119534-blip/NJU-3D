"""West field stand and perforated screen, read from the track-side G09 view."""
from math import pi,exp,sin,cos

from geometry import SCALE,lerp,rect,mapxy,ring
from facade import glazed


FIELD=(366.,452.)
EYE=(385.6163,452.,1.798)
TARGET=(253.,452.,27.537)
LENS=21.7592
FRONT=-47.55
BACK=-59.1
COVER=6.78
HEIGHT=3.54
TUNNELS=[(-35.71,2.74),(-18.18,2.72),(0.,11.66),(18.18,2.72),(35.71,2.74)]


def terraces(p,y,Y):
    w=Y-y
    n=10
    dy=(FRONT-BACK)/n
    # Ten seated terraces, two intermediate aisle risers per tier.
    p.stair('step',FRONT,(y+Y)*.5,.023,FRONT-BACK,w,HEIGHT,n,pi)
    seats=max(1,int(w/.617))
    for j in range(n):
        z=.023+(j+1)*HEIGHT/n
        x=FRONT-(j+.35)*dy
        for k in range(seats):
            v=y+w*(k+.5)/seats
            tone=('alabaster','step','shell','shell','cloud')[(k*17+j*11+(j+k)//11)%5]
            p.box(tone,x,v,z+.074,.494,w/seats-.022,.159)
            p.box('base',x+.247,v,z+.053,.037,w/seats-.039,.054)


def tribune(s,park):
    p=s.site('06_sport','west_tribune','西区运动场 | 看台五通道与悬挑顶棚',*FIELD,tags=(32,))
    s.meta['west_portals']=[dict(axis=y,width=w,soffit=2.651) for y,w in TUNNELS]
    s.avoid(p,rect(-60.84,0,30.18,113.6))
    p.slab('stone',-79.5,-57.62,-46.68,57.62,-.233,.011)
    p.slab('walk',-78.81,-7.56,-46.73,7.56,.007,.017)
    y=-53.53
    for middle,w in TUNNELS:
        center=middle==0.
        a=middle-w/2
        b=middle+w/2
        stair=1.484
        terraces(p,y,a-stair-.2)
        for sign in (-1,1):
            edge=middle+w*.506*sign
            v=edge+stair*.5*sign
            p.stair('step',FRONT,v,.019,FRONT-BACK,stair,HEIGHT,20,pi)
            if not center:
                p.beam('cloud',(FRONT,edge,.47),(BACK,edge,3.95),.309,.782)
                p.beam('alum',(FRONT,edge,.87),(BACK,edge,4.35),.319,.09)
            else:
                p.box('cloud',(BACK+FRONT)/2,edge,1.571,FRONT-BACK,.315,3.171)
            for i in range(4 if center else 2):
                p.box('light',FRONT-1.28-(0 if center else 4.68)-i*2.74,
                      edge-sign*.477,2.593,1.225,.122,.064)
        # The main tunnel reads straight through. The four smaller side
        # mouths are tucked under the bevelled rear half of the steps.
        right=FRONT if center else FRONT-4.61
        p.slab('cloud',BACK,a,right,b,2.651,3.067)
        p.box('alabaster',right-.113,middle,2.884,.317,w+.36,.78)
        p.slab('step',BACK,a,right-.31,b,3.032,3.231)
        p.rail((right-.261,a,3.245),(right-.261,b,3.245),1.037,1.07,glass=center)
        if not center:
            for Y in (a,b):
                p.box('stone',(BACK+right)*.5,Y,1.413,right-BACK,.252,2.812)
        y=b+stair+.2
    terraces(p,y,53.53)
    # Roof is supported from the walkway, leaving the front row unobstructed.
    p.slab('step',-63.97,-53.58,BACK,53.58,3.198,HEIGHT+.028)
    p.rail((-63.93,-50.79,HEIGHT+.028),(-63.93,50.79,HEIGHT+.028),1.146,1.289,glass=True)
    for j in range(18):
        y=-53.91+6.34*j
        p.box('pearl',-60.4,y,5.129,.276,.242,3.252)
        p.beam('white',(-64.15,y,COVER-.26),(-46.97,y,COVER-.21),.149,.314)
        p.beam('slate',(-60.29,y,COVER-.81),(-54.2,y,COVER-.19),.1,.137)
    p.slab('pearl',-64.44,-55.31,-46.41,55.31,COVER-.159,COVER+.029)
    p.box('white',-46.51,.0,COVER-.08,.22,110.62,.246)
    for j in range(30):
        p.box('opal',-53.38,-53.65+3.694*j,COVER-.199,12.38,.087,.066)
    # The rear is also observable from the narrow path at the gym entrance.
    for side in (-1,1):
        p.stair('step',-71.16,side*52.15,.012,7.24,2.73,HEIGHT+.016,21,0)
        for y in (50.84*side,53.46*side):
            p.rail((-71.13,y,.061),(-64.09,y,HEIGHT+.051),1.01,1.14,glass=True)
        for j in range(7):
            y=side*(5.9+6.56*j)
            p.box('alabaster',-62.,y,1.658,.414,.497,3.32)
        for j in range(5):
            y=side*(8.5+j*9.12)
            park.local(p,'human',-65.57,y,.014,j*.67,conf=j%7)
        # The feet rest on tier 2 and the seat on tier 3. Keep the two
        # openings and their stairs clear when changing the stand plan.
        for j in (13.47,29.36):
            assert min(abs(side*j-t)-w/2 for t,w in TUNNELS)>2.
            park.local(p,'seated',-50.23,side*j,.739,.037*side,conf=int(j)%5)
    for y in (-45.,-28.47,-10.,12.02,29.,47.):
        p.box('stone',-67.8,y,.28,1.79,5.01,.534)
        p.box('fern',-67.8,y,.512,1.614,4.881,.159)
        for j in (-1,0,1):
            park.local(p,'shrub',-67.8,y+1.484*j,.621,.5*y,k=.81,conf=j+2,mode=1)


def vertex(t,v):
    # This surface curls inward above the central entry. It follows a
    # photograph, not a fabrication drawing. t in -1..+1, v in 0..1.
    y=47.60*t
    depression=exp(-((y/9.17)**2))
    x=-83.49-(2.19+2.47*v)*depression+.27*sin(v*pi)*cos(t*pi)
    y=y*(1.-.181*depression*(.41+.59*v))
    z=6.02+16.135*v-.553*depression*(v**2)
    return x,y,z


def panel_color(i,j,X):
    q=(sin(i*.137+j*.331)+.73*cos(i*.096-j*.598)+.33*sin(j*.225-i*.336))
    # Pale tiles are denser near both ends and the upper edge.
    t=.46*abs(X)+.32*(j/17)+.201*q+.208*sin(i*4.97+j*3.796)+.09*cos(i*.213)
    if t>.915:return 'pearl'
    if t>.842:return 'ivory'
    if t>.679:return 'clay'
    if t<.098:return 'winery'
    return 'vermilion' if i%3 else 'scarlet'


def screen(s):
    # Attached to the gym, in the field frame so the aperture is on centre.
    p=s.site('06_sport','west_veil','文体中心 | 东侧彩色方片幕墙',*FIELD,tags=(30,))
    cols=102
    rows=18
    count=0
    for i in range(cols+1):
        a=(2*i/cols-1)
        for j in range(rows):
            b=j/rows
            p1=vertex(a,b);p2=vertex(a,b+1/rows)
            p.beam('charcoal',p1,p2,.061,.079)
            if i==cols:continue
            p3=vertex(a+2/cols,b);p4=vertex(a+2/cols,b+1/rows)
            p.beam('iron',p1,p3,.069,.064)
            if j==rows-1:p.beam('steel',p2,p4,.092,.093)
            if abs(i+.5-cols/2)<(j-8)*.67 and j<rows-1:continue
            q=lerp(lerp(p1,p4,.5),lerp(p2,p3,.5),.5)
            tone=panel_color(i,j,a)
            def inside(A,B):
                pt=lerp(lerp(p1,p3,A),lerp(p2,p4,A),B)
                return (pt[0]+.109,pt[1],pt[2])
            p.poly(tone,[inside(.099,.079),inside(.901,.079),inside(.901,.921),inside(.099,.921)])
            p.box('winery',q[0]+.045,q[1],q[2],.173,.118,.146)
            count+=1
    s.meta['west_screen']=dict(grid=[cols,rows],panels=count,inferred=True)
    for sign in (-1,1):
        for j in range(5):
            y=sign*(10.2+8.57*j)
            p.box('steel',-85.14,y,10.78,.273,.293,21.58)
            for z in (6.31,10.89,15.46,21.14):p.box('slate',-84.56,y,z,1.92,.151,.16)
    # The through-view under the gallery ends in glass, red slanted members
    # and clerestories. Side doors flank the clear sight line.
    p.slab('walk',-97.,-26.,-78.80,26.,-.217,.013)
    p.slab('pearl',-97.,-23.,-79.,23.,5.741,6.174)
    for a,b in [(-22.68,-7.22),(-4.78,4.78),(7.22,22.68)]:
        glazed(p,(-86.71,a),(-86.71,b),.027,5.78,1.251,'clear','steel')
    for sign in (-1,1):
        for y in (3.11,7.34,12.16,16.14):
            p.beam('scarlet',(-92.8,sign*y,.031),(-92.8,sign*(y+5.45),5.882),.531,1.19)
        p.box('light',-93.16,sign*3.43,2.61,.116,2.33,4.87)
    p.box('vision',-94.1,0,2.91,.11,37.25,5.728)
    for sign in (-1,1):
        p.beam('vermilion',(-86.91,sign*4.42,.016),(-86.91,sign*2.61,5.935),.954,1.642)
        p.box('light',-87.25,sign*3.49,3.31,.508,1.445,4.49)
        p.box('teak',-88.9,sign*1.39,1.372,.325,.187,2.733)
    for j in range(12):
        p.box('steel',-94.03,-17.6+j*3.2,2.91,.153,.191,5.832)


def cameras(s):
    from gym_frame import views
    views(s)
    def world(x,y,z):
        return (*mapxy(FIELD[0]+x/SCALE,FIELD[1]-y/SCALE),z)
    def station(key,label,eye,target,lens):
        s.camera(key,label,world(*eye),world(*target),lens)
    s.camera('WestField','西区运动场中轴',(*mapxy(*EYE[:2]),EYE[2]),
             (*mapxy(*TARGET[:2]),TARGET[2]),LENS)
    station('WestPass','看台下的穿场通道',(-43.59,.084,1.606),(-83.,0,1.92),27.11)
    station('StadiumRear','看台背面架空步道',(-71.45,-38.,1.61),(-60.13,13.38,3.74),23.)
    station('WestAisle','西看台入口',(-42.01,-14.59,1.61),(-54.61,-17.,3.63),19.3)
    station('WestVeil','文体中心筛墙',(-66.88,-19.61,4.1),(-84.37,4.11,10.31),20.2)
    station('TribuneAir','运动场看台低空',(-6.1,-83.,42.26),(-57.,.0,6.48),29.64)


def hall(s,park):
    import gym_shell
    gym_shell.build(s,park)
    dropoff(s,park)


def dropoff(s,park):
    p=s.site('06_sport','gym_lawn','文体中心 | 西廊绿岛',253,452,tags=(30,))
    s.avoid(p,rect(-62.,0.,28.72,38.06))
    p.slab('walk',-64.31,-20.43,-49.91,20.43,-.21,.027)
    p.slab('asphalt',-98.12,-9.68,-63.92,9.68,-.234,.052)
    p.prism('asphalt',ring(-66.88,0,15.2,19.72,52),-.123,.059)
    p.prism('step',ring(-61.08,0,3.8,15.98,52),.047,.226)
    p.prism('fern',ring(-61.08,0,3.59,15.72,52),.215,.259)
    for sign in (-1,1):
        for j in range(2):
            y=sign*(5.973+6.15*j)
            park.local(p,'tree',-61.84,y,.229,.543*j,k=.839,conf=2,mode='sapling')
        for j in range(8):
            x=-61.79+1.23*cos(.61*j);y=sign*(1.11+1.83*j)
            park.local(p,'shrub',x,y,.241,.357*j,k=.834,conf=j%3,mode='spec')
        p.slab('step',-91.,sign*11.14-1.45,-78.09,sign*11.14+1.45,-.21,.117)
        for i in range(13):
            x=-92.8+1.63*i
            y=sign*(13.214+2.25*sin(i*pi/13)+.31*cos(i*2))
            park.local(p,'shrub',x,y,.04,.721*i,k=.929,conf=i%5,mode='spec' if i%3==1 else 1)
        for j in range(3):
            park.local(p,'tree',(-86.1,-78.29,-75.38)[j],sign*(15.7+2.163*j),.021,
                       -.328*j,k=.868 if j==2 else 1.114,conf=j%3,mode='sapling')
    park.local(p,'tree',-60.97,1.45,.246,.219,k=.993,conf=4,mode='sapling')
